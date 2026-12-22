"""Sube video + miniatura + subtítulos a YouTube (Data API v3, OAuth).

Uso: python upload.py <proyecto_dir> [--canal es|pt]
Credenciales (por canal):  ~/.yt-agent/client_secret.json  (OAuth "Desktop app")
Token guardado en:          ~/.yt-agent/token_<canal>.json  (se crea en el primer login)
Requiere: pip install google-api-python-client google-auth-oauthlib
Nunca publica en público directamente: usa metadata.privacidad (default private)
o programa con metadata.publicar_en (RFC3339).
"""
import json
import sys

from googleapiclient.errors import HttpError
from pathlib import Path

from common import load_json, save_json

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]
CRED_DIR = Path.home() / ".yt-agent"


def service(canal):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    tok = CRED_DIR / f"token_{canal}.json"
    creds = Credentials.from_authorized_user_file(str(tok), SCOPES) if tok.exists() else None
    if creds:
        creds._token_uri = "https://www.googleapis.com/oauth2/v4/token"
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            secret = CRED_DIR / "client_secret.json"
            if not secret.exists():
                sys.exit(f"Falta {secret}. Ver references/setup.md")
            creds = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES).run_local_server(port=0)
        tok.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds, client_options={"api_endpoint": "https://www.googleapis.com/"})


CUOTA = {"quotaExceeded", "uploadLimitExceeded", "rateLimitExceeded", "dailyLimitExceeded", "userRateLimitExceeded"}


def razon(e):
    try:
        d = json.loads(e.content.decode())["error"]
        return (d.get("errors") or [{}])[0].get("reason") or d.get("status") or d.get("message", "")
    except Exception:
        return str(e)[:200]


def main():
    from googleapiclient.http import MediaFileUpload
    proj = Path(sys.argv[1])
    g = load_json(proj / "guion.json")
    canal = sys.argv[sys.argv.index("--canal") + 1] if "--canal" in sys.argv else g["lang"]
    m = load_json(proj / "salida" / "metadata.json")
    if m["errores"]:
        print("AVISOS de metadata:", *m["errores"], sep="\n - ")
    yt = service(canal)
    if g.get("publicar_al_terminar"):  # Top 10 en cascada: sale apenas termina (10 min para que YouTube procese)
        from datetime import datetime, timedelta, timezone
        cuando = datetime.now(timezone.utc) + timedelta(minutes=10)
        obj = g.get("publicar_objetivo")  # Top 10: 06:00 locales del domingo; si ya pasó, sale apenas sube
        if obj:
            cuando = max(cuando, datetime.fromisoformat(obj.replace("Z", "+00:00")))
        previa = g.get("publicar_despues_de")  # el Mundial cierra la vuelta al mundo: nunca antes que América
        if previa:
            pg = Path(__file__).resolve().parent.parent / previa / "guion.json"
            pp = load_json(pg).get("seo", {}).get("publicar_en") if (pg.parent / "publicado.json").exists() else None
            if pp:  # si la previa aún no figura subida en esta copia, manda publicar_objetivo (ya va 30 min después)
                cuando = max(cuando, datetime.fromisoformat(pp.replace("Z", "+00:00")) + timedelta(minutes=30))
        m["publicar_en"] = cuando.strftime("%Y-%m-%dT%H:%M:%SZ")
        g.setdefault("seo", {})["publicar_en"] = m["publicar_en"]
        save_json(g, proj / "guion.json")

    # Enlace de suscripción en la descripción (orden del Fundador, 1-dic-2026); 1 unidad de cuota
    try:
        cid = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
        sub = {"pt": "🔔 Inscreva-se", "it": "🔔 Iscriviti", "en": "🔔 Subscribe"}.get(m["idioma"], "🔔 Suscríbete")
        linea = f"{sub}: https://www.youtube.com/channel/{cid}?sub_confirmation=1"
        if "sub_confirmation" not in m["descripcion"]:
            resto = m["descripcion"].encode()[:4950 - len(linea.encode()) - 2].decode(errors="ignore")
            m["descripcion"] = linea + "\n\n" + resto
    except Exception as ex:
        print("AVISO enlace de suscripción:", str(ex)[:120])
    status = {"privacyStatus":"private" if m.get("publicar_en") else m["privacidad"],
              "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": bool(g.get("contenido_sintetico", True))}
    if m.get("publicar_en"):
        status["publishAt"] = m["publicar_en"]
    body = {"snippet": {"title": m["titulo"], "description": m["descripcion"], "tags": m["tags"],
                        "categoryId": m["categoria_id"], "defaultLanguage": m["idioma"],
                        "defaultAudioLanguage": m["idioma"]},
            "status": status}
    locs = g.get("seo", {}).get("localizaciones") or {}
    partes = "snippet,status"
    if locs:
        def corta(t, n):  # YouTube mide la descripción en BYTES (árabe, chino y coreano ocupan 2-3 por letra)
            t = (t or "").replace("<", "‹").replace(">", "›")
            return t.encode()[:n].decode(errors="ignore").strip()
        body["localizations"] = {l: {"title": (v.get("title") or m["titulo"])[:100], "description": corta(v.get("description"), 4900)}
                                 for l, v in locs.items() if l != m["idioma"]}
        partes += ",localizations"
    req = yt.videos().insert(part=partes, body=body,
                             media_body=MediaFileUpload(str(proj / "salida" / "video.mp4"),
                                                        chunksize=16 * 1024 * 1024, resumable=True))
    resp = None
    try:
        while resp is None:
            st, resp = req.next_chunk()
            if st:
                print(f"subiendo {int(st.progress() * 100)}%")
    except HttpError as e:
        motivo = razon(e)
        print(f"ERROR YouTube ({e.resp.status}): {motivo}", flush=True)
        if motivo in CUOTA:
            print(f"CUOTA_AGOTADA {motivo}", flush=True)
            sys.exit(75)
        raise
    vid = resp["id"]
    print("video:", f"https://youtu.be/{vid}")
    # se guarda YA: si un paso extra falla, el video no se vuelve a subir (sin duplicados)
    save_json({"video_id": vid, "url": f"https://youtu.be/{vid}", "estado": status},
              proj / "salida" / "publicado.json")
    print("OK publicado.json")

    def extra(nombre, fn):
        try:
            fn()
        except HttpError as e:
            print(f"AVISO: {nombre} no se aplicó ({razon(e)}); el video ya está subido", flush=True)

    extra("miniatura", lambda: yt.thumbnails().set(
        videoId=vid, media_body=MediaFileUpload(str(proj / "salida" / "miniatura.jpg"))).execute())
    srt = proj / "salida" / "subtitulos.srt"
    # Shorts: YouTube genera los subtítulos solo; no se suben para ahorrar 400 unidades de cuota por video
    # (orden del Fundador, 1-dic-2026). Los largos sí llevan su .srt.
    if srt.exists() and g.get("tipo") != "short":
        extra("subtítulos", lambda: yt.captions().insert(
            part="snippet", body={"snippet": {"videoId": vid, "language": m["idioma"],
                                              "name": m["idioma"].upper(), "isDraft": False}},
            media_body=MediaFileUpload(str(srt))).execute())
    if m.get("lista_id"):
        extra("lista", lambda: yt.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": m["lista_id"], "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute())


if __name__ == "__main__":
    main()
