"""Separa un motor (grupo de canales) en su propio repositorio (skill director-motores, ruta de 13 motores).

Uso: python scripts/separar_motor.py <salida> --canales escuela-sabatica-es,escola-sabatina-pt \
        --workflows producir,latido,validar,vigia-semana,leccion-semanal,verificar-tokens,diagnostico \
        --skills youtube-agent-skill,director-canales,director-motores,control-calidad --nombre "Escuela Sabática"
Copia: scripts/, los workflows pedidos, .github/agenda.json filtrado, canales.json solo con esos canales (+ _idiomas_extra),
sus carpetas canales/<canal>/ con todo el historial (publicado.json incluidos), investigacion/ (índices), assets/, voces_ref/,
requirements y las skills pedidas. No copia secretos (no están en el repo). Después: git init/push al repo nuevo.
"""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("salida")
ap.add_argument("--canales", required=True)
ap.add_argument("--workflows", required=True)
ap.add_argument("--skills", default="")
ap.add_argument("--nombre", required=True)
a = ap.parse_args()
out = Path(a.salida)
canales = a.canales.split(",")
wfs = [w if w.endswith(".yml") else w + ".yml" for w in a.workflows.split(",")]
out.mkdir(parents=True, exist_ok=True)


def cp(rel):
    src, dst = ROOT / rel, out / rel
    if not src.exists():
        return
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "salida", "*.mp4", "*.wav"))
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


for rel in ["scripts", "investigacion", "assets", "voces_ref", "fuentes", ".gitignore", "requirements.txt"]:
    cp(rel)
for c in canales:
    cp(f"canales/{c}")
for f in ["canales/tendencias.json"]:
    cp(f)
for w in wfs:
    cp(f".github/workflows/{w}")
for s in [s for s in a.skills.split(",") if s]:
    cp(f"skills/{s}")

todos = json.loads((ROOT / "canales.json").read_text())
nuevo = {k: v for k, v in todos.items() if k in canales or k.startswith("_")}
(out / "canales.json").write_text(json.dumps(nuevo, ensure_ascii=False, indent=2) + "\n")

ag = json.loads((ROOT / ".github" / "agenda.json").read_text())
ag["tareas"] = [t for t in ag["tareas"] if t["workflow"] in wfs]
(out / ".github" / "agenda.json").write_text(json.dumps(ag, ensure_ascii=False, indent=1) + "\n")

t = json.loads((ROOT / "canales" / "tendencias.json").read_text())
t["canales"] = {k: v for k, v in t["canales"].items() if k in canales}
(out / "canales" / "tendencias.json").write_text(json.dumps(t, ensure_ascii=False, indent=2) + "\n")

(out / "CLAUDE.md").write_text(
    f"# Motor {a.nombre}\n\n"
    f"Motor independiente separado de `daviddiazosorio73-debug/canales-agent` (ruta de 13 motores, orden del Fundador 14-dic-2026).\n"
    f"Canales: {', '.join(canales)}. Las reglas generales (citas, GEO, Shorts, visuales, viralidad) son las de `CLAUDE.md` de canales-agent "
    f"y de la skill director-canales; las de estos canales están en su sección de ese archivo y en `skills/`.\n"
    f"- Proyecto de Google Cloud propio: secretos `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` de este repo.\n"
    f"- Nunca borres un `publicado.json`. Horarios en `.github/agenda.json` (los lanza latido.yml).\n")
(out / "README.md").write_text(f"# Motor {a.nombre}\n\nCanales: {', '.join(canales)}.\n")
print("listo:", out, "·", len(list(out.rglob('*'))), "archivos")
