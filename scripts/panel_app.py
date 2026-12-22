"""Datos del «Centro de mando» (app del Fundador): canales con semana pasada, hoy y próximos 7 días → crm/panel.json.
La tarea diaria del CRM le suma tema, controles y decisiones (de la hoja CRM) y lo escribe en la app (doc panel/estado)."""
import glob
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
hoy = (datetime.now(timezone.utc) - timedelta(hours=5)).date()
d = json.loads(Path("canales.json").read_text())
est = json.loads(Path("crm/estado.json").read_text()) if Path("crm/estado.json").exists() else {"canales": {}}
MOTOR = {"escuela-sabatica-es": "1 Escuela Sabática", "escola-sabatina-pt": "1 Escuela Sabática", "parachique": "1 Escuela Sabática",
         "top10-redes": "2 Tops", "mayordom": "3 Mayordomía", "cryptuline": "4 Cryptuline", "spri": "5 Intervencionismo",
         "inicmes": "5 Intervencionismo", "dadios7": "6 Salud", "nutricion-andreia": "6 Salud", "imex": "7 Comerciales",
         "brycto": "8 Postblockchain", "metavirtualizer": "9 Virtualización", "pentagono": "10 Minería", "inmodad": "11 Bienes raíces",
         "llgo": "12 Control central", "blueocean": "13 NFTs"}
canales = []
for k, v in d.items():
    if not isinstance(v, dict) or k.startswith("_"):
        continue
    e = est["canales"].get(k, {})
    items = []
    for g in sorted(glob.glob(f"canales/{k}/proyectos/{hoy}*/guion.json")):
        j = json.loads(Path(g).read_text()); s = j.get("seo", {})
        items.append({"tipo": j.get("tipo"), "titulo": (s.get("titulo") or j.get("tema") or "")[:90],
                      "utc": (s.get("publicar_en") or "")[11:16], "subido": Path(g).with_name("publicado.json").exists()})
    canales.append({"id": k, "nombre": v.get("nombre"), "motor": MOTOR.get(k, ""), "activo": bool(v.get("activo")),
                    "espejo": bool(v.get("espejo_de")), "pub7": e.get("publicados_7d", 0), "espejo7": e.get("publicados_espejo_7d", 0),
                    "prog7": e.get("programados_7d", 0), "sig": e.get("guiones_semana_siguiente", 0), "hoy": items,
                    "tendencia": e.get("tendencia_desde"), "tema": "Por definir"})
out = {"actualizado": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
       "crm": "https://docs.google.com/spreadsheets/d/1eunMZq3axwRM0kqaByMvnxA_XZtRhC0ZL8FO3bgobE4/edit", "canales": canales, "controles": [], "decisiones": []}
Path("crm/panel.json").write_text(json.dumps(out, ensure_ascii=False))
print(len(canales), "canales")
