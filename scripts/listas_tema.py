"""Listas por tema de MayorDom, en el orden de canales/mayordom/listas_tema.json (aprobadas por el Fundador, 22-dic-2026).

Busca cada video por un fragmento de su título PÚBLICO y solo lo agrega si coincide exactamente un video largo.
Sin APLICAR=1 solo muestra el emparejamiento. Idempotente: no repite listas ni videos. Nunca borra nada.
"""
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from upload import service  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "canales" / "mayordom"
CANAL_ID = "UCxGgMCMbyiCvRo_T-haI_Ug"
EST = BASE / "listas_tema_estado.json"


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def segundos(d):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def paginas(recurso, **kw):
    tok = None
    while True:
        r = recurso.list(maxResults=50, pageToken=tok, **kw).execute()
        yield from r.get("items", [])
        tok = r.get("nextPageToken")
        if not tok:
            return


def main():
    aplicar = os.environ.get("APLICAR") == "1"
    cfg = json.loads((BASE / "listas_tema.json").read_text())
    est = json.loads(EST.read_text()) if EST.exists() else {"ids": {}}
    yt = service("mayordom")
    canal = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    if canal["id"] != CANAL_ID:
        sys.exit("La llave no es del canal MayorDom")
    ids = [i["contentDetails"]["videoId"] for i in
           paginas(yt.playlistItems(), part="contentDetails", playlistId=canal["contentDetails"]["relatedPlaylists"]["uploads"])]
    vids, vistas = [], {}
    est["cortos"], est["atascados"] = [], []
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,status,contentDetails,statistics", id=",".join(ids[i:i + 50])).execute()["items"]:
            seg, t = segundos(v["contentDetails"].get("duration")), v["snippet"]["title"]
            if v["status"].get("uploadStatus") != "processed" or not seg:  # subidas que no terminaron de procesar
                est["atascados"].append({"id": v["id"], "titulo": t, "seg": seg, "estado": v["status"].get("uploadStatus"),
                                         "privacidad": v["status"]["privacyStatus"], "subido": v["snippet"]["publishedAt"]})
            elif seg <= 180 and v["status"]["privacyStatus"] == "public":
                est["cortos"].append([v["id"], int(v.get("statistics", {}).get("viewCount", 0)), t])
            if v["status"]["privacyStatus"] == "public" and "#short" not in v["snippet"]["title"].lower() \
                    and segundos(v["contentDetails"].get("duration")) > 180:
                vids.append((v["id"], v["snippet"]["title"]))
                vistas[v["id"]] = int(v.get("statistics", {}).get("viewCount", 0))
    rep = {}
    nuevos = {}
    for gj in sorted((BASE / "proyectos").glob("*/guion.json")):
        pub = gj.parent / "publicado.json"
        g = json.loads(gj.read_text())
        if gj.parent.name[:10] < "2026-12-22" or g.get("tipo") not in ("sermon", "analisis") or not pub.exists():
            continue
        destino = g["seo"].get("listas_tema") or ([cfg["listas"][0]["nombre"]] if g["tipo"] == "sermon" else [])
        for n in destino:
            nuevos.setdefault(n, []).append(json.loads(pub.read_text())["video_id"])
    plan = []
    for l in cfg["listas"]:
        filas, orden = [], []
        for frag in l["videos"]:
            if re.match(r"[\w-]{11}\|", frag):
                c = [(i, t) for i, t in vids if i == frag[:11]]
            else:
                c = [(i, t) for i, t in vids if norm(frag) in norm(t)]
            if len(c) > 1 and len({t for _, t in c}) == 1:  # copias con el mismo título: la más vista
                est.setdefault("copias", {})[frag] = {i: vistas[i] for i, _ in c}
                c = [max(c, key=lambda x: vistas[x[0]])]
            filas.append({"busca": frag, "hallados": [f"{i} {t}" for i, t in c]})
            if len(c) == 1:
                orden.append(c[0][0])
        for v in nuevos.get(l["nombre"], []):  # largos nuevos del motor, por fecha
            if v not in orden and any(i == v for i, _ in vids):
                orden.append(v)
        rep[l["nombre"]] = filas
        plan.append((l, orden))
    est["cortos"].sort(key=lambda x: -x[1])
    est["emparejamiento"] = rep
    est["largos_publicos"] = [f"{i} {t}" for i, t in vids]
    try:
        if aplicar:
            mias = {p["snippet"]["title"]: p["id"] for p in paginas(yt.playlists(), part="snippet", mine=True)}
            for l, orden in plan:
                pid = est["ids"].get(l["nombre"]) or mias.get(l["nombre"])
                nueva = not pid
                if nueva:
                    pid = yt.playlists().insert(part="snippet,status", body={
                        "snippet": {"title": l["nombre"], "description": l["descripcion"], "defaultLanguage": "es"},
                        "status": {"privacyStatus": "public"}}).execute()["id"]
                    time.sleep(8)  # una lista nueva tarda unos segundos en existir para la API
                est["ids"][l["nombre"]] = pid
                en = [] if nueva else [x["snippet"]["resourceId"]["videoId"] for x in
                                       paginas(yt.playlistItems(), part="snippet", playlistId=pid)]
                for n, v in enumerate(orden):
                    if v in en:
                        continue
                    pos = sum(1 for x in orden[:n] if x in en)
                    yt.playlistItems().insert(part="snippet", body={"snippet": {
                        "playlistId": pid, "position": pos,
                        "resourceId": {"kind": "youtube#video", "videoId": v}}}).execute()
                    en.insert(pos, v)
                time.sleep(3)
                real = [x["snippet"]["resourceId"]["videoId"] for x in paginas(yt.playlistItems(), part="snippet", playlistId=pid)]
                est.setdefault("verificado", {})[l["nombre"]] = {"videos": len(real), "orden_ok": real == orden}
                print("OK", l["nombre"], pid, len(real), real == orden)
    finally:
        EST.write_text(json.dumps(est, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
