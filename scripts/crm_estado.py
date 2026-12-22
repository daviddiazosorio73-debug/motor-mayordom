"""Estado para el CRM del proyecto (sin Claude): producción por canal, cuota y fallos → crm/estado.json.
La tarea diaria «Canales: CRM (directora de proyecto)» copia esto a la hoja «CRM YouTube Project»."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ahora = datetime.now(timezone.utc)
hoy = (ahora - timedelta(hours=5)).date()  # Lima
canales = json.loads((ROOT / "canales.json").read_text())
tend = json.loads((ROOT / "canales" / "tendencias.json").read_text())["canales"]
out = {"generado_utc": ahora.strftime("%Y-%m-%d %H:%M"), "hoy_lima": hoy.isoformat(), "canales": {}, "cuota": {}, "reporte": []}
prox_dom = hoy + timedelta(days=(6 - hoy.weekday()) % 7 or 7)
for k, v in canales.items():
    if not isinstance(v, dict) or k.startswith("_"):
        continue
    base = ROOT / "canales" / k / "proyectos"
    proys = [p for p in base.glob("*/guion.json")] if base.exists() else []
    def dia(p):
        return p.parent.name[:10]
    prog = [p for p in proys if hoy.isoformat() <= dia(p) < (hoy + timedelta(days=7)).isoformat()]
    pub = [p for p in proys if (hoy - timedelta(days=7)).isoformat() <= dia(p) < hoy.isoformat() and (p.parent / "publicado.json").exists()]
    sin = [p.parent.name for p in proys if (hoy - timedelta(days=2)).isoformat() <= dia(p) < hoy.isoformat() and not (p.parent / "publicado.json").exists()]
    sig = [p for p in proys if prox_dom.isoformat() <= dia(p) < (prox_dom + timedelta(days=7)).isoformat()]
    espejo = 0  # un espejo sube videos de otros canales: se cuentan sus publicado_<espejo>.json en las fuentes
    for fuente in v.get("espejo_de") or []:
        for p in (ROOT / "canales" / fuente / "proyectos").glob(f"*/publicado_{k}.json"):
            if (hoy - timedelta(days=7)).isoformat() <= p.parent.name[:10] < hoy.isoformat():
                espejo += 1
    out["canales"][k] = {"nombre": v.get("nombre"), "activo": v.get("activo"), "programados_7d": len(prog), "publicados_7d": len(pub),
                         "publicados_espejo_7d": espejo, "sin_subir_ult_48h": sin[:10], "guiones_semana_siguiente": len(sig),
                         "tendencia_desde": tend.get(k, {}).get("desde")}
for f in ("cuota.json", "cuota_B.json"):
    p = ROOT / "canales" / f
    out["cuota"][f] = json.loads(p.read_text()) if p.exists() else None
rep = ROOT / "reporte.md"
if rep.exists():
    txt = rep.read_text()
    out["reporte_fecha"] = txt.splitlines()[0] if txt else ""
    if "## Fallos" in txt:
        out["reporte"] = [l for l in txt.split("## Fallos", 1)[1].split("##", 1)[0].splitlines() if l.strip().startswith("-")][:15]
(ROOT / "crm").mkdir(exist_ok=True)
(ROOT / "crm" / "estado.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({k: (v["programados_7d"], v["publicados_7d"], len(v["sin_subir_ult_48h"])) for k, v in out["canales"].items()}))
