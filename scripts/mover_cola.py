"""Un solo uso (migración 23-dic-2026): trae del motor viejo los Reels pendientes de MayorDom (archivo + ficha de la cola)."""
import json, os, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
VIEJO, NUEVO = "daviddiazosorio73-debug/canales-agent", os.environ["GITHUB_REPOSITORY"]
pend = json.loads((ROOT / "canales/mayordom/cola_por_traer.json").read_text())
cp = ROOT / "canales/mayordom/meta_cola.json"
cola = json.loads(cp.read_text())
gh = lambda *a, c=True: subprocess.run(["gh", *a], check=c)
if gh("release", "view", "meta-cola", "-R", NUEVO, c=False).returncode:
    gh("release", "create", "meta-cola", "-R", NUEVO, "--title", "Cola de Reels para Instagram y Facebook", "--notes", "Archivos temporales: se borran solos al publicarse en Meta.")
quedan = []
with tempfile.TemporaryDirectory() as t:
    for x in pend:
        if any(c["asset"] == x["asset"] for c in cola):
            continue
        if gh("release", "download", "meta-cola", "-R", VIEJO, "-p", x["asset"], "-D", t, "--clobber", c=False).returncode:
            print("SIN ARCHIVO", x["asset"]); quedan.append(x); continue
        gh("release", "upload", "meta-cola", str(Path(t) / x["asset"]), "-R", NUEVO, "--clobber")
        cola.append(x); print("traído", x["asset"])
cp.write_text(json.dumps(cola, ensure_ascii=False, indent=2))
(ROOT / "canales/mayordom/cola_por_traer.json").write_text(json.dumps(quedan, ensure_ascii=False, indent=2))
