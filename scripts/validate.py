"""Valida guion.json antes de gastar créditos de voz.

Uso: python validate.py <proyecto_dir>
"""
import json
import re
import sys
from pathlib import Path

from common import load_json

RANGO = {  # palabras (~150 por minuto)
    "intro": (700, 1250),            # 5-8 min
    "diario": (800, 1800),           # 6-12 min
    "resumen_viernes": (550, 1100),  # 4-7 min
    "repaso_sabado": (2200, 3800),   # 15-25 min
    "sermon": (1500, 3600),          # 10-24 min (Semana de Mayordomía)
    "analisis": (1400, 3000),        # 10-20 min (martes/jueves)
    "short": (90, 190),
    "divulgacion": (1000, 2600),     # 7-17 min (Cryptuline: ciencia de la espirulina)
    "top10": (700, 2700),            # 5-18 min (Top 10 Redes Sociales)              # 40-75 s vertical
}


def proj_canal():
    p = Path(sys.argv[1]).resolve()
    return p.parent.parent.name


def main():
    g = load_json(Path(sys.argv[1]) / "guion.json")
    err, warn = [], []
    for k in ["lang", "tipo", "tema", "escenas", "seo", "miniatura"]:
        if k not in g:
            err.append(f"Falta campo '{k}'.")
    if err:
        sys.exit("\n".join(err))
    if g["tipo"] not in RANGO:
        err.append(f"tipo debe ser uno de: {', '.join(RANGO)}.")
    if g["lang"] not in ("es", "pt", "en", "fr", "it"):
        err.append("lang debe ser 'es', 'pt', 'en', 'fr' o 'it'.")
    ids = [e.get("id") for e in g["escenas"]]
    if len(set(ids)) != len(ids) or not all(ids):
        err.append("Cada escena necesita un 'id' único.")
    for e in g["escenas"]:
        if not re.fullmatch(r"[a-z0-9_-]+", e.get("id", "")):
            err.append(f"id inválido: {e.get('id')} (solo a-z, 0-9, _ -)")
        if len(e.get("texto", "")) > 4500:
            err.append(f"Escena {e['id']}: texto > 4500 caracteres; divídela.")
    caps = [e for e in g["escenas"] if e.get("capitulo")]
    if g["tipo"] != "short" and (not g["escenas"][0].get("capitulo") or len(caps) < 3):
        err.append("Se necesitan ≥3 escenas con 'capitulo' y la primera debe tenerlo.")
    palabras = sum(len(e["texto"].split()) for e in g["escenas"])
    lo, hi = RANGO.get(g["tipo"], (0, 99999))
    if not lo <= palabras <= hi:
        warn.append(f"{palabras} palabras; esperado {lo}-{hi} para tipo '{g['tipo']}'.")
    if len(g["seo"].get("titulo", "")) > 100:
        err.append("seo.titulo > 100 caracteres.")
    if proj_canal() == "mayordom" and (g.get("fecha") or "") >= "2026-12-27":
        tit = g["seo"].get("titulo", "")
        largo_t = g["tipo"] in ("sermon", "analisis")
        if re.search(r"\|\s*(Mayordom|Consejos|Análisis|Cap)|cap[íi]tulo \d|\bcap\. ?\d", tit, re.I) and largo_t:
            warn.append("Título: quita «| Mayordomía… capítulo N»; el capítulo va en la descripción.")
        if largo_t and len(tit) > 70:
            warn.append(f"Título viral: {len(tit)} caracteres; máximo 70.")
        if not re.search(r"[¿?!¡…:«\d]", tit):
            warn.append("Título viral: le falta gancho (pregunta, cifra, conflicto o contraste).")
        if g["tipo"] == "short" and not g.get("largo_relacionado"):
            warn.append("Short sin «largo_relacionado» (carpeta del largo o ID de YouTube).")
        if largo_t and len(g["seo"].get("titulos_alternativos") or []) < 2:
            warn.append("Faltan 2 «seo.titulos_alternativos» para probar en Studio.")
    for k in ["linea1"]:
        if not g["miniatura"].get(k):
            err.append(f"miniatura.{k} vacío.")
    # SEO y calendario (avisos)
    seo = g["seo"]
    for lg in (g.get("audios_extra") or {}):
        falta = [e["id"] for e in g["escenas"] if not e.get(f"texto_{lg}")]
        if falta:
            warn.append(f"Pista de audio «{lg}»: escenas sin texto_{lg}: {', '.join(falta)} (irán en silencio).")
    if g["tipo"] == "short" and not g.get("top10_short"):
        sinq = [e["id"] for e in g["escenas"] if not (e.get("visual") or {}).get("query")]
        if sinq:
            warn.append(f"Short: escenas sin visual.query (imagen/video 4K alusivo, en inglés): {', '.join(sinq)}.")
    if g["tipo"] == "short" and "#shorts" not in seo.get("titulo", "").lower():
        warn.append("Short sin #shorts en el título.")
    if not seo.get("descripcion"):
        warn.append("seo.descripcion vacía.")
    if seo.get("privacidad") != "private":
        warn.append("seo.privacidad debería ser 'private' (YouTube lo publica a la hora de publicar_en).")
    pub = seo.get("publicar_en")
    if pub:
        from datetime import datetime, timezone
        try:
            if datetime.fromisoformat(pub.replace("Z", "+00:00")) <= datetime.now(timezone.utc):
                warn.append(f"publicar_en {pub} ya pasó.")
        except ValueError:
            err.append(f"publicar_en inválido: {pub} (usa AAAA-MM-DDTHH:MM:SSZ).")
    # Escuela Sabática ES/PT: cada Short sigue el tema del día verificado (investigacion/leccion_*.json)
    ruta = str(Path(sys.argv[1]).resolve())
    if g["tipo"] == "short" and ("escuela-sabatica" in ruta or "escola-sabatina" in ruta):
        fecha = g.get("fecha", "")
        dia_idx = None
        for f in sorted((Path(__file__).resolve().parent.parent / "investigacion").glob("leccion_*.json")):
            dia_idx = json.loads(f.read_text()).get("fechas", {}).get(fecha) or dia_idx
        tl = g.get("tema_leccion") or {}
        if not dia_idx or not dia_idx.get("dia"):
            err.append(f"Escuela Sabática: el tema del día {fecha} no está verificado en investigacion/leccion_*.json. "
                       "No escribas temas generales: pide el tema al Fundador y agrégalo al índice.")
        elif tl.get("dia") != dia_idx["dia"] or tl.get("leccion") != dia_idx["leccion"]:
            err.append(f"Escuela Sabática: tema_leccion debe ser {{'leccion': {dia_idx['leccion']}, 'dia': '{dia_idx['dia']}'}} "
                       "(copiado del índice) y el Short debe tratar ese tema.")
    # Cryptuline: cumplimiento (+18, consulta médica, foco en espirulina, sin promesas de cura)
    if "cryptuline" in str(Path(sys.argv[1]).resolve()):
        texto = " ".join(e["texto"] for e in g["escenas"]).lower() + " " + seo.get("titulo", "").lower()
        desc = seo.get("descripcion", "").lower()
        # Desde la edición del 29-nov-2026 todo el canal se centra en la investigación sobre espirulina (orden del Fundador, 17-nov-2026)
        fecha_p = (g.get("fecha") or Path(sys.argv[1]).resolve().name)[:10]
        if fecha_p >= "2026-11-29" and not re.search(r"espirulina|spirulina|arthrospira|limnospira", texto):
            err.append("Cryptuline: desde el 29-nov-2026 cada video trata de la investigación sobre espirulina "
                       "(Arthrospira / Limnospira; platensis y maxima). Ver canales/cryptuline/ruta.json → semanas.")
        if "18 años" not in desc and "+18" not in desc:
            err.append("Cryptuline: falta el aviso de público mayor de 18 años en la descripción.")
        if "médico" not in desc:
            err.append("Cryptuline: falta «consulta a tu médico» en la descripción.")
        if "pubmed.ncbi.nlm.nih.gov" not in desc:
            warn.append("Cryptuline: la descripción no tiene enlaces de PubMed.")
        for w in ("cura ", "curar", "previene", "prevenir", "garantiza", "milagro"):
            if w in texto:
                warn.append(f"Cryptuline: revisar «{w.strip()}» (sin promesas de cura o prevención).")
        if g.get("revision_medica") not in ("pendiente", "aprobada", "observada"):
            warn.append("Cryptuline: falta revision_medica (pendiente | aprobada | observada).")
    # Canales con veto de alimentos (Nutrición de Andreia: solo alimentos limpios, Levítico 11; no se explica en el video)
    canal = Path(sys.argv[1]).resolve().parent.parent.name
    veto = (load_json(Path(__file__).resolve().parent.parent / "canales.json").get(canal) or {}).get("veto_alimentos") or {}
    if veto:
        loc = seo.get("localizaciones") or {}
        textos = {g["lang"]: [e.get("texto", "") for e in g["escenas"]] + [seo.get("titulo", ""), seo.get("descripcion", ""),
                                                                          json.dumps(g.get("miniatura", ""), ensure_ascii=False)],
                  "en": [(e.get("visual") or {}).get("query", "") for e in g["escenas"]]}
        for lg in veto:
            textos.setdefault(lg, [])
            textos[lg] += [e.get(f"texto_{lg}", "") for e in g["escenas"]] + list((loc.get(lg) or {}).values())
        etiquetas = " ".join(seo.get("etiquetas") or seo.get("tags") or [])
        for lg, vetadas in veto.items():
            t = " ".join(textos.get(lg, [])).lower() + (" " + etiquetas.lower() if lg in (g["lang"], "en") else "")
            malas = sorted({w for w in vetadas if re.search(rf"(?<!\w){re.escape(w.lower())}(?!\w)", t)})
            if malas:
                err.append(f"{canal}: alimento fuera de la lista del canal ({lg}): {', '.join(malas)}. Cambiar por otro alimento, sin explicar.")
    for w in warn:
        print("AVISO:", w)
    if err:
        sys.exit("ERRORES:\n - " + "\n - ".join(err))
    print(f"OK guion: {len(ids)} escenas, {palabras} palabras (~{palabras / 150:.1f} min)")


if __name__ == "__main__":
    main()
