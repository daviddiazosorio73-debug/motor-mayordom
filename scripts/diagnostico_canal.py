"""Diagnóstico de un canal (sin Claude): ¿la llave es del canal correcto y los videos del motor están públicos?
Uso: python scripts/diagnostico_canal.py <canal> [<canal> ...]  → diag/<canal>.md (costo ~5 unidades por canal)."""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from upload import service  # noqa: E402
from runner import token_file  # noqa: E402

canales = json.loads((ROOT / "canales.json").read_text())
for canal in sys.argv[1:]:
    out = [f"# Diagnóstico {canal}"]
    try:
        if not token_file(canal, canales[canal]):
            raise RuntimeError(f"falta el secreto {canales[canal]['secreto']}")
        yt = service(canal)
        me = yt.channels().list(part="snippet,statistics", mine=True).execute()["items"][0]
        esperado = canales[canal].get("youtube_id")
        out.append(f"- Llave de: {me['snippet']['title']} ({me['id']}) · esperado {esperado} · "
                   f"{'OK' if me['id'] == esperado else 'NO COINCIDE'} · {me['statistics'].get('subscriberCount')} subs · "
                   f"{me['statistics'].get('videoCount')} videos")
        pubs = sorted(glob.glob(str(ROOT / "canales" / canal / "proyectos" / "*" / "publicado.json")))[-63:]
        ids = {json.loads(Path(p).read_text())["video_id"]: Path(p).parent.name for p in pubs}
        vistos = {}
        lista = list(ids)
        for i in range(0, len(lista), 50):
            for v in yt.videos().list(part="status,statistics,snippet", id=",".join(lista[i:i + 50])).execute().get("items", []):
                vistos[v["id"]] = v
        out.append("\n| Proyecto | video | estado | publishAt | subida | vistas | canal |\n|---|---|---|---|---|---|---|")
        for vid, proy in ids.items():
            v = vistos.get(vid)
            if not v:
                out.append(f"| {proy[:40]} | {vid} | NO EXISTE / no es de esta llave | | | | |")
                continue
            st = v["status"]
            out.append(f"| {proy[:40]} | {vid} | {st.get('privacyStatus')} | {st.get('publishAt', '')} | "
                       f"{st.get('uploadStatus')} {st.get('rejectionReason', '') or st.get('failureReason', '')} | "
                       f"{v.get('statistics', {}).get('viewCount')} | {v['snippet']['channelId'] == me['id']} |")
    except Exception as e:
        out.append(f"ERROR: {str(e)[:400]}")
    (ROOT / "diag").mkdir(exist_ok=True)
    (ROOT / "diag" / f"{canal}.md").write_text("\n".join(out) + "\n")
    print("\n".join(out[:2]))
