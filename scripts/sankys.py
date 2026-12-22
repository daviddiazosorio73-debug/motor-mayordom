"""Sankys (canal UCgdLai7Q6Rw1BjujAqD9WQg): publica Shorts en YouTube (y Reels en Facebook/Instagram si hay llave).

Cola: canales/sankys/cola.json (la llena sankys_gen.planificar; el MP4 se arma al subir y no se guarda en el repo).
Cada hora (workflow sankys.yml):
  1) YouTube: sube programado (privado + publishAt) lo que sale en las próximas 30 h, máx. SUBIDAS_POR_CORRIDA.
     Si la hora ya pasó, lo publica al momento (máx. 1 atrasado por corrida; los muy atrasados se saltan).
  2) Facebook + Instagram: Reels a su hora (si existe META_PAGE_TOKEN_SANKYS).
Proyecto de Google Cloud B (cuota aparte): GOOGLE_CLIENT_ID_B / GOOGLE_CLIENT_SECRET_B + REFRESH_TOKEN_SANKYS.
Sin llave, se salta sin fallar. Nunca imprime tokens (repo público).
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "canales" / "sankys"
COLA = DIR / "cola.json"
CUOTA_F = ROOT / "canales" / "cuota_B.json"     # cuota del proyecto B (compartida con sus canales)
PAUSA_F = DIR / "pausa.json"                    # límite de subidas del propio canal
CANAL_ID = "UCgdLai7Q6Rw1BjujAqD9WQg"
VENTANA_H = 30
SUBIDAS_POR_CORRIDA = 6
ATRASO_MAX_H = 3


def ahora():
    return datetime.now(timezone.utc)


def fecha(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def guardar(cola):
    COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n")


def en_pausa(f):
    if f.exists():
        hasta = fecha(json.loads(f.read_text())["hasta"])
        if ahora() < hasta:
            return hasta
    return None


def pausar(f, motivo):
    h = ahora().replace(hour=8, minute=5, second=0, microsecond=0)  # 03:05 Lima (reinicio de cuota en dic-mar)
    if h <= ahora():
        h += timedelta(days=1)
    f.write_text(json.dumps({"hasta": h.strftime("%Y-%m-%dT%H:%M:%SZ"), "motivo": motivo}))
    print("YouTube: pausa hasta", h.isoformat(), "·", motivo)


def youtube(cola):
    rt, cid = os.environ.get("REFRESH_TOKEN_SANKYS"), os.environ.get("GOOGLE_CLIENT_ID_B")
    if not (rt and cid):
        print("YouTube: falta REFRESH_TOKEN_SANKYS; no se sube nada.")
        return
    for f in (CUOTA_F, PAUSA_F):
        h = en_pausa(f)
        if h:
            print("YouTube: en pausa hasta", h.isoformat(), f.name)
            return
    d = Path.home() / ".yt-agent"; d.mkdir(exist_ok=True)
    (d / "token_sankys.json").write_text(json.dumps({
        "client_id": cid, "client_secret": os.environ["GOOGLE_CLIENT_SECRET_B"], "refresh_token": rt,
        "token_uri": "https://oauth2.googleapis.com/token",
        "scopes": ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]}))
    import upload
    import sankys_gen
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    yt = upload.service("sankys")
    try:  # seguridad: la llave debe ser del canal Sankys
        mio = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    except Exception as e:
        print("YouTube: no pude leer el canal de la llave:", str(e)[:150]); return
    if mio != CANAL_ID:
        print("YouTube: la llave REFRESH_TOKEN_SANKYS es de OTRO canal; no se sube nada."); return
    subidas = atrasados = 0
    for it in sorted(cola, key=lambda x: x["publicar_en"]):
        if it.get("youtube_id") or it.get("pausado") or subidas >= SUBIDAS_POR_CORRIDA:
            continue
        t = fecha(it["publicar_en"])
        if t > ahora() + timedelta(hours=VENTANA_H):
            continue
        status = {"selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}
        if t > ahora() + timedelta(minutes=5):
            status.update(privacyStatus="private", publishAt=it["publicar_en"])
        else:
            if atrasados >= 1 or t < ahora() - timedelta(hours=ATRASO_MAX_H):
                it.setdefault("saltado", "atrasado"); continue
            atrasados += 1
            status["privacyStatus"] = "public"
        import musica_marca
        desc = (f"🔔 Suscríbete: https://www.youtube.com/channel/{CANAL_ID}?sub_confirmation=1\n\n" + it["descripcion"]
                + "\n\n" + musica_marca.credito("sankys"))
        body = {"snippet": {"title": it["titulo"][:100], "description": desc[:4900], "tags": it.get("tags", []),
                            "categoryId": "26", "defaultLanguage": "es", "defaultAudioLanguage": "es"}, "status": status}
        try:
            archivo = sankys_gen.asegurar_video(it)
        except Exception as e:
            print("Render: error", it["clave"], str(e)[:300]); it["render_error"] = str(e)[:300]; guardar(cola); continue
        try:
            req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(
                str(archivo), chunksize=8 * 1024 * 1024, resumable=True))
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
        except HttpError as e:
            r = upload.razon(e)
            print("YouTube: error", it["clave"], r)
            if r == "uploadLimitExceeded":
                pausar(PAUSA_F, "Sankys: límite de subidas del canal"); return
            if any(k in str(e) for k in upload.CUOTA):
                pausar(CUOTA_F, "Sankys: cuota del proyecto B agotada"); return
            continue
        it["youtube_id"] = resp["id"]; it["youtube_url"] = "https://youtube.com/shorts/" + resp["id"]
        subidas += 1
        guardar(cola)
        print("YouTube OK", it["clave"], it["youtube_url"], status["privacyStatus"], status.get("publishAt", ""))


def meta_reels(cola):
    tok = os.environ.get("META_PAGE_TOKEN_SANKYS")
    if not tok:
        print("Meta: falta META_PAGE_TOKEN_SANKYS; no se publica en Facebook/Instagram.")
        return
    import meta
    import sankys_gen
    try:
        page_id, ig_id, ptok = meta.ids(tok, os.environ.get("META_PAGINA_SANKYS") or None)
    except Exception as e:
        print("Meta: no pude leer la Página:", meta.limpio(str(e))[:200]); return
    for it in sorted(cola, key=lambda x: x["publicar_en"]):
        t = fecha(it["publicar_en"])
        if t > ahora() or t < ahora() - timedelta(hours=ATRASO_MAX_H) or it.get("meta_intentos", 0) >= 3:
            continue
        if it.get("facebook_url") and (it.get("instagram_url") or not ig_id):
            continue
        archivo = sankys_gen.asegurar_video(it)
        for red, campo in (("facebook", "facebook_url"), ("instagram", "instagram_url")):
            if it.get(campo) or (red == "instagram" and not ig_id):
                continue
            texto = (it.get("texto_reel") or it["descripcion"]).replace("d=yt", "d=fb" if red == "facebook" else "d=ig")
            try:
                it[campo] = (meta.reel_facebook if red == "facebook" else meta.reel_instagram)(
                    page_id if red == "facebook" else ig_id, ptok, archivo, texto)
                print("Meta OK", red, it["clave"], it[campo])
            except Exception as e:
                it["meta_intentos"] = it.get("meta_intentos", 0) + 1
                it["meta_error"] = meta.limpio(str(e))[:300]
                print("Meta: error", red, it["clave"], it["meta_error"])
            guardar(cola)
        return


# Páginas extra de Facebook (orden del Fundador, 11-dic-2026): 1-2 Reels de Sankys al día, solo de aquí en adelante.
# Se usa la llave de MayorDom (ya tiene asignadas esas Páginas). El perfil personal no se puede: la API de Meta no publica en perfiles.
EXTRA_FB = {"iasd": ("947670215326110", "Iglesia Adventista San Luis"),
            "club": ("595880837242385", "Club de Aventureros y Conquistadores Josué")}
EXTRA_DESDE = "2026-12-11T15:00:00Z"
EXTRA_TIPOS = ("coleccion", "app")  # 1 de cada tipo por día de Lima = 2 diarios


def meta_extra(cola):
    tok = os.environ.get("META_PAGE_TOKEN_MAYORDOM")
    if not tok:
        print("Meta extra: falta META_PAGE_TOKEN_MAYORDOM; no se publica en San Luis ni en el club.")
        return
    import meta
    import sankys_gen
    dia = lambda it: (fecha(it["publicar_en"]) - timedelta(hours=5)).date()  # noqa: E731
    for clave, (pagina, nombre) in EXTRA_FB.items():
        try:
            pid, _, ptok = meta.ids(tok, pagina)
        except Exception as e:
            print(f"Meta extra: no pude abrir «{nombre}»:", meta.limpio(str(e))[:200]); continue
        for it in sorted(cola, key=lambda x: x["publicar_en"]):
            t = fecha(it["publicar_en"])
            tipo = it["clave"].rsplit("-", 1)[-1]
            if (tipo not in EXTRA_TIPOS or it["publicar_en"] < EXTRA_DESDE or t > ahora()
                    or t < ahora() - timedelta(hours=ATRASO_MAX_H)):
                continue
            ex = it.setdefault("extra_fb", {})
            if ex.get(clave) or ex.get(clave + "_intentos", 0) >= 3:
                continue
            if any(o is not it and (o.get("extra_fb") or {}).get(clave) and dia(o) == dia(it)
                   and o["clave"].rsplit("-", 1)[-1] == tipo for o in cola):
                continue  # ya salió el de este tipo hoy en esa Página
            texto = (it.get("texto_reel") or it["descripcion"]).replace("d=yt", "d=" + clave)
            try:
                ex[clave] = meta.reel_facebook(pid, ptok, sankys_gen.asegurar_video(it), texto)
                print(f"Meta extra OK {nombre}", it["clave"], ex[clave])
            except Exception as e:
                ex[clave + "_intentos"] = ex.get(clave + "_intentos", 0) + 1
                print(f"Meta extra: error {nombre}", it["clave"], meta.limpio(str(e))[:200])
            guardar(cola)


def rehacer(cola):
    """REHACER=1: borra de YouTube los Shorts aún no publicados para volver a subirlos (p. ej. música nueva)."""
    rt, cid = os.environ.get("REFRESH_TOKEN_SANKYS"), os.environ.get("GOOGLE_CLIENT_ID_B")
    if not (rt and cid):
        return
    d = Path.home() / ".yt-agent"; d.mkdir(exist_ok=True)
    (d / "token_sankys.json").write_text(json.dumps({
        "client_id": cid, "client_secret": os.environ["GOOGLE_CLIENT_SECRET_B"], "refresh_token": rt,
        "token_uri": "https://oauth2.googleapis.com/token",
        "scopes": ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]}))
    import upload
    yt = upload.service("sankys")
    if yt.channels().list(part="id", mine=True).execute()["items"][0]["id"] != CANAL_ID:
        print("Rehacer: la llave no es del canal Sankys"); return
    for it in cola:
        if it.get("youtube_id") and fecha(it["publicar_en"]) > ahora() + timedelta(minutes=15):
            try:
                yt.videos().delete(id=it["youtube_id"]).execute()
                print("Rehacer: borrado", it["clave"], it["youtube_id"])
                it.pop("youtube_id"); it.pop("youtube_url", None)
            except Exception as e:
                print("Rehacer: no se pudo borrar", it["clave"], str(e)[:150])
    guardar(cola)


if __name__ == "__main__":
    cola = json.loads(COLA.read_text()) if COLA.exists() else []
    if os.environ.get("REHACER") == "1":
        rehacer(cola)
    import sankys_gen
    try:
        print("Plan:", sankys_gen.planificar(cola), "Shorts agregados")
    except Exception as e:
        print("Plan: no pude leer el catálogo:", str(e)[:200])
    guardar(cola)
    youtube(cola)
    meta_reels(cola)
    meta_extra(cola)
    # limpieza: la cola guarda 35 días de historial (el plan no repite productos en 30 días)
    lim = ahora() - timedelta(days=35)
    cola[:] = [it for it in cola if fecha(it["publicar_en"]) >= lim]
    guardar(cola)
