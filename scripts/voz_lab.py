"""Laboratorio de voz del Fundador (sin Claude, gratis): limpia, corta, mide y cataloga sus grabaciones
para elegir las mejores referencias de la voz clonada (Chatterbox) por emoción y especialización.

Uso:  python scripts/voz_lab.py <carpeta_con_audios> [--etiquetas etiquetas.json]
- Entrada: audios del Fundador (m4a, mp3, wav, ogg/opus de WhatsApp). Nombre sugerido: <emocion>_<especialidad>_<n>.m4a
  (p. ej. gancho_sermon_1.m4a, noticiero_top10_2.m4a, oracion_general_1.m4a).
- Proceso: mono 24 kHz, filtro de ruido suave (afftdn), corte de silencios al inicio y al final, volumen a -20 LUFS.
- Medidas por clip: duración, volumen (LUFS), pico, ruido de fondo estimado, relación señal/ruido, voz activa (%).
- Salida: voz_lab/limpios/*.wav (NO se suben al repo: son la voz del Fundador) y voz_lab/catalogo.json (solo medidas
  y etiquetas) con la recomendación de cada clip: «referencia» (10-20 s, SNR >= 25 dB, sin recortes), «útil» o «repetir».
Las referencias aprobadas por el Fundador se cifran con VOICE_KEY a voces_ref/<clave>.wav.enc (clave = emoción o perfil:
gancho, enfasis, narrativo, ensenanza, agil, calido, reflexivo, oracion, noticiero) y tts.py las usa solas.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

EMOCIONES = ["gancho", "enfasis", "narrativo", "ensenanza", "agil", "calido", "reflexivo", "oracion", "noticiero"]


def medir(wav):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af",
                        "ebur128=peak=true,astats=metadata=0", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    pico = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    ruido = re.findall(r"Noise floor dB:\s+(-?[\d.inf]+)", r)
    rms = re.findall(r"RMS level dB:\s+(-?[\d.inf]+)", r)
    dur = re.findall(r"Duration: (\d+):(\d+):([\d.]+)", r)
    d = int(dur[0][0]) * 3600 + int(dur[0][1]) * 60 + float(dur[0][2]) if dur else 0.0
    f = lambda xs: float(xs[-1]) if xs and xs[-1] not in ("-inf", "inf") else None
    sil = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", "silencedetect=n=-40dB:d=0.4", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    callado = sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", sil))
    m = {"duracion_s": round(d, 1), "lufs": f(lufs), "pico_dbfs": f(pico), "rms_db": f(rms), "ruido_db": f(ruido),
         "voz_activa_pct": round(100 * (1 - callado / d), 0) if d else 0}
    m["snr_db"] = round(m["rms_db"] - m["ruido_db"], 1) if m["rms_db"] is not None and m["ruido_db"] is not None else None
    return m


def veredicto(m):
    if m["pico_dbfs"] is not None and m["pico_dbfs"] > -0.5:
        return "repetir", "saturado (recorte): grabar más lejos del micrófono"
    if m["snr_db"] is not None and m["snr_db"] < 20:
        return "repetir", "mucho ruido de fondo: habitación más silenciosa"
    if 10 <= m["duracion_s"] <= 20 and (m["snr_db"] or 0) >= 25 and m["voz_activa_pct"] >= 70:
        return "referencia", "apto como referencia de la voz clonada"
    if m["duracion_s"] < 6:
        return "repetir", "muy corto: 10 a 20 s"
    return "útil", "sirve para analizar; como referencia, mejor un tramo de 10 a 20 s"


def main():
    src = Path(sys.argv[1])
    out = Path("voz_lab"); (out / "limpios").mkdir(parents=True, exist_ok=True)
    etq = json.loads(Path(sys.argv[sys.argv.index("--etiquetas") + 1]).read_text()) if "--etiquetas" in sys.argv else {}
    cat = []
    for a in sorted(p for p in src.iterdir() if p.suffix.lower() in (".m4a", ".mp3", ".wav", ".ogg", ".opus", ".aac", ".webm")):
        limpio = out / "limpios" / (a.stem + ".wav")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(a), "-ac", "1", "-ar", "24000", "-af",
                        "highpass=f=70,afftdn=nf=-25,silenceremove=start_periods=1:start_threshold=-45dB:"
                        "stop_periods=-1:stop_threshold=-45dB:stop_duration=0.6,loudnorm=I=-20:TP=-1.5:LRA=11",
                        str(limpio)], check=True)
        partes = a.stem.lower().split("_")
        m = medir(limpio)
        v, por = veredicto(m)
        cat.append({"archivo": a.name, "emocion": next((p for p in partes if p in EMOCIONES), etq.get(a.name, {}).get("emocion")),
                    "especialidad": partes[1] if len(partes) > 1 else etq.get(a.name, {}).get("especialidad"),
                    "importancia": etq.get(a.name, {}).get("importancia"), "evento": etq.get(a.name, {}).get("evento"),
                    **m, "veredicto": v, "motivo": por})
        print(f"{a.name}: {v} · {m['duracion_s']} s · SNR {m['snr_db']} dB · {por}")
    (out / "catalogo.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1))
    faltan = [e for e in EMOCIONES if not any(c["emocion"] == e and c["veredicto"] == "referencia" for c in cat)]
    print("Emociones sin referencia aún:", ", ".join(faltan) or "ninguna")


if __name__ == "__main__":
    main()
