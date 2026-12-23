"""Qué video largo lleva cada Short («Vídeo relacionado» en YouTube Studio; la API de YouTube no permite ponerlo).

Fuente: "largo_relacionado" del guion (carpeta del largo o ID de YouTube). Si falta, propone el largo de la misma semana
con más palabras en común y lo marca «sugerido». Escribe canales/mayordom/enlaces_shorts.json (estado: pendiente | hecho;
«hecho» solo tras comprobarlo en Studio) y ENLACES_SHORTS.md, con enlaces directos, para la sesión con Studio abierto.
"""
import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "canales" / "mayordom"
LARGOS = ("sermon", "analisis")
COMUNES = set("para como pero porque cuando donde esta este esto dios biblia iglesia shorts sobre todo todos quien desde hasta".split())


def leer(d):
    pub = d / "publicado.json"
    return json.loads((d / "guion.json").read_text()), (json.loads(pub.read_text()) if pub.exists() else None)


def palabras(g):
    t = f"{g.get('tema', '')} {g['seo'].get('titulo', '')} " + " ".join(str(e.get("referencia") or "") for e in g.get("escenas", []))
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return {w for w in re.findall(r"[a-z0-9]{4,}", t) if w not in COMUNES}


def largo_de(proj, g):
    """{'id', 'titulo'} del largo indicado en el guion, si ya está subido."""
    rel = g.get("largo_relacionado")
    if not rel:
        return None
    d = Path(proj).parent / rel
    if (d / "guion.json").exists():
        gl, pub = leer(d)
        return {"id": pub["video_id"], "titulo": gl["seo"]["titulo"]} if pub else None
    if re.fullmatch(r"[\w-]{11}", rel):
        for p in Path(proj).parent.glob("*/publicado.json"):
            if json.loads(p.read_text()).get("video_id") == rel:
                return {"id": rel, "titulo": leer(p.parent)[0]["seo"]["titulo"]}
    return None


def main():
    ruta = BASE / "enlaces_shorts.json"
    E = json.loads(ruta.read_text())
    proys = {d.parent.name: leer(d.parent) for d in sorted((BASE / "proyectos").glob("*/guion.json"))}
    titulos = {p["video_id"]: g["seo"]["titulo"] for g, p in proys.values() if p}
    est = json.loads((BASE / "listas_tema_estado.json").read_text())
    vistas = {i: v for i, v, _ in est.get("cortos", [])}
    titulos.update({i: t for i, _, t in est.get("cortos", [])})
    titulos.update(dict(x.split(" ", 1) for x in est.get("largos_publicos", [])))
    ahora = datetime.now(timezone.utc)
    for n, (g, p) in proys.items():
        if g.get("tipo") != "short" or not p or p["video_id"] in E["enlaces"]:
            continue
        lg, modo = largo_de(BASE / "proyectos" / n, g), "guion"
        if not lg:
            if g.get("largo_relacionado"):
                continue  # el largo aún no se sube: se resuelve en otra corrida
            dia = date.fromisoformat(n[:10])
            ini = dia - timedelta(days=(dia.weekday() + 1) % 7)
            c = [(len(palabras(g) & palabras(gl)), pl["video_id"]) for m, (gl, pl) in proys.items()
                 if gl.get("tipo") in LARGOS and pl and ini <= date.fromisoformat(m[:10]) <= ini + timedelta(days=6)]
            if not c:
                continue
            lg, modo = {"id": max(c)[1]}, "sugerido"
        E["enlaces"][p["video_id"]] = {"largo": lg["id"], "estado": "pendiente", "origen": modo}
    ruta.write_text(json.dumps(E, ensure_ascii=False, indent=1))
    pen = sorted((k for k, v in E["enlaces"].items() if v["estado"] == "pendiente"), key=lambda k: -vistas.get(k, 0))
    L = [f"# Shorts por enlazar a su video largo · {ahora - timedelta(hours=5):%Y-%m-%d} · {len(pen)} pendientes", "",
         "Studio → columna derecha → «Vídeo relacionado» → elegir el largo → Guardar. «Sugerido»: revisar que el tema coincida.", "",
         "| Vistas | Short | Video largo | Origen |", "|---|---|---|---|"]
    for k in pen:
        v = E["enlaces"][k]
        L.append(f"| {vistas.get(k, '—')} | [{titulos.get(k, k).replace('|', '·')}](https://studio.youtube.com/video/{k}/edit) | "
                 f"[{titulos.get(v['largo'], v['largo']).replace('|', '·')}](https://youtu.be/{v['largo']}) | {v.get('origen', 'guía del Fundador')} |")
    (BASE / "ENLACES_SHORTS.md").write_text("\n".join(L) + "\n")
    print(f"enlaces: {len(pen)} pendientes de {len(E['enlaces'])}")


if __name__ == "__main__":
    main()
