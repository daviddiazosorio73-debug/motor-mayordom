"""Narración por escena, 100 % gratis. TTS_MOTOR: piper (offline, por defecto), chatterbox (voz del
Fundador) o edge (voces neuronales de Microsoft). ElevenLabs (de pago) fue retirado el 2026-11-01.
Voz edge: variable EDGE_VOICE (por defecto es-MX-JorgeNeural). Ritmo: EDGE_RATE (ej. -5%).

Uso: python tts.py <proyecto_dir> [--mock]
Lee <proyecto_dir>/guion.json; escribe audio/<id>.mp3 y audio/<id>.align.json
--mock: audio en silencio con duración estimada (para probar sin API key).
"""
import os
import sys
from pathlib import Path

from common import duration, load_json, run, save_json

WPS = 2.5  # palabras/segundo para estimación en modo mock


def mock_scene(text, mp3, align):
    words = text.split()
    dur = max(2.0, len(words) / WPS)
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
         "-t", f"{dur:.2f}", "-c:a", "libmp3lame", "-b:a", "128k", str(mp3)])
    starts, ends, chars = [], [], list(text)
    step = dur / max(1, len(chars))
    for i in range(len(chars)):
        starts.append(i * step)
        ends.append((i + 1) * step)
    save_json({"characters": chars, "character_start_times_seconds": starts,
               "character_end_times_seconds": ends}, align)


EDGE_VOICE = os.environ.get("EDGE_VOICE", "es-MX-JorgeNeural")
EDGE_RATE = os.environ.get("EDGE_RATE", "-4%")


VOZ_DIR = Path(__file__).resolve().parent.parent / "voces" / os.environ.get("PIPER_VOZ", "vits-piper-es_MX-claude-high")
_TTS = None


def piper_scene(text, mp3, align):
    """Voz neuronal offline gratis (Piper vía sherpa-onnx). Tiempos estimados por longitud de palabra."""
    global _TTS
    import sherpa_onnx, soundfile as sf
    if _TTS is None:
        onnx = next(VOZ_DIR.glob("*.onnx"))
        _TTS = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
            vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=str(onnx), tokens=str(VOZ_DIR / "tokens.txt"),
                                                       data_dir=str(VOZ_DIR / "espeak-ng-data")), num_threads=2)))
    a = _TTS.generate(text, sid=0, speed=float(os.environ.get("PIPER_SPEED", "0.93")))
    if len(a.samples) == 0:
        raise RuntimeError("La voz no generó audio (revisar versión de sherpa-onnx; probado con 1.13.8).")
    wav = str(mp3) + ".wav"
    sf.write(wav, a.samples, a.sample_rate)
    run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100",
         "-c:a", "libmp3lame", "-b:a", "160k", str(mp3)])
    os.remove(wav)
    dur = len(a.samples) / a.sample_rate
    chars = list(text)
    w = [0.6 if c == " " else (4.0 if c in ".!?" else (2.0 if c in ",;:" else 1.0)) for c in chars]
    k = dur * 0.97 / sum(w)
    st, en, t = [], [], 0.0
    for x in w:
        st.append(t); t += x * k; en.append(t)
    save_json({"characters": chars, "character_start_times_seconds": st,
               "character_end_times_seconds": en}, align)


_CB = None


# Estilos de locución: (expresividad, cfg [más bajo = más pausado/dramático], tempo, pausa entre frases)
ESTILOS = {
    "gancho":     (0.75, 0.40, 1.04, 0.20),  # enérgico, atrapa en los primeros segundos
    "enfasis":    (0.70, 0.40, 1.00, 0.25),
    "narrativo":  (0.55, 0.50, 1.00, 0.25),  # historias e ilustraciones
    "ensenanza":  (0.45, 0.50, 1.00, 0.25),  # explicación clara
    "agil":       (0.50, 0.55, 1.07, 0.15),  # shorts, listas, repasos
    "calido":     (0.50, 0.45, 0.97, 0.30),  # aplicación, invitación
    "reflexivo":  (0.40, 0.35, 0.94, 0.40),  # preguntas para meditar
    "oracion":    (0.35, 0.30, 0.92, 0.45),  # oración, cierre solemne
}
# Perfil de noticiero (Top 10, orden del Fundador 27-nov-2026): la voz del Fundador como presentador de noticias:
# ritmo firme y algo más rápido, energía media-alta sin gritar, pausas cortas entre frases.
NOTICIERO = {
    "gancho":  (0.68, 0.45, 1.05, 0.16),
    "enfasis": (0.66, 0.45, 1.02, 0.22),  # podio: un poco más lento y marcado
    "agil":    (0.55, 0.50, 1.06, 0.14),
    "calido":  (0.52, 0.48, 1.02, 0.20),
}
MAPA_ID = {"gancho": "gancho", "intro": "gancho", "cierre": "reflexivo", "oracion": "oracion",
           "aplicacion": "calido", "reto": "calido", "historia": "narrativo", "lenador": "narrativo",
           "mensaje": "agil"}


def estilo(emocion, text):
    """Elige el estilo: campo 'emocion' de la escena, o lo infiere del id y del texto."""
    e = emocion if emocion in ESTILOS else None
    if not e:
        t = text.lower()
        if "oremos" in t or "amén" in t:
            e = "oracion"
        elif t.count("?") >= 3:
            e = "reflexivo"
        elif t.count("!") >= 2:
            e = "enfasis"
        else:
            e = "ensenanza"
    return ESTILOS[e]


def recorta_silencio(w, sr, umbral=0.012, margen=0.06):
    """Quita el silencio del inicio y del final de una toma (deja 60 ms): pausas parejas entre frases."""
    import torch
    x = w.squeeze(0)
    voz = (x.abs() > umbral).nonzero()
    if voz.numel() == 0:
        return w
    a = max(0, int(voz[0]) - int(sr * margen))
    b = min(x.shape[0], int(voz[-1]) + int(sr * margen))
    return x[a:b].unsqueeze(0) if b > a else w


def corta_cola(w, sr, resto=0.24, fundido=0.05):
    """Quita el soplo que Chatterbox a veces inventa después de la última palabra (avisado por el Fundador, 23-dic-2026).
    Busca el último tramo con voz de verdad (energía de 80 a 1000 Hz cerca del nivel normal), deja 0,24 s para que una
    «s» final no se corte y termina en fundido. recorta_silencio no lo veía: el soplo suena más fuerte que su umbral."""
    import numpy as np
    import torch
    x = w.squeeze(0).cpu().numpy()
    n = int(sr * 0.03)
    k = len(x) // n
    if k < 20:
        return w
    esp = np.abs(np.fft.rfft(x[:k * n].reshape(k, n) * np.hanning(n), axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / sr)
    grave = 10 * np.log10(esp[:, (f >= 80) & (f <= 1000)].sum(axis=1) + 1e-10)
    centro = (esp * f).sum(axis=1) / (esp.sum(axis=1) + 1e-10)  # un soplo fuerte se delata por agudo
    arm = np.zeros(k)  # la voz vibra (armónica); el soplo no: aire de principio a fin
    for i, y in enumerate(x[:k * n].reshape(k, n)):
        c = np.correlate(y - y.mean(), y - y.mean(), "full")[n - 1:]
        arm[i] = c[int(sr / 400): int(sr / 70)].max() / (c[0] + 1e-9)
    con_voz = np.where((grave > np.percentile(grave, 85) - 13) & (centro < 1500) & (arm > 0.52))[0]
    if not len(con_voz):
        return w
    fin = min(len(x), int((con_voz[-1] + 1) * n + sr * resto))
    y = x[:fin].copy()
    m = min(int(sr * fundido), len(y))
    y[-m:] *= np.linspace(1, 0, m)
    if len(x) - fin > sr * 0.15:
        print(f"  soplo final quitado: {(len(x) - fin) / sr:.2f} s", flush=True)
    return torch.from_numpy(y).unsqueeze(0).to(w.dtype)


def chatterbox_scene(text, mp3, align, lang, emocion=None, perfil=None):
    """Voz clonada del Fundador (Chatterbox, MIT). Referencia descifrada en voces/david.wav."""
    global _CB
    if _CB is None:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        try:
            _CB = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model="v3")
        except TypeError:
            _CB = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    # Laboratorio de voz (orden del Fundador 14-dic-2026): si hay una referencia aprobada para esta emoción o
    # especialización (voces/<clave>.wav, descifrada de voces_ref/<clave>.wav.enc), se usa; si no, david.wav.
    vdir = Path(__file__).resolve().parent.parent / "voces"
    claves = [c for c in (perfil if isinstance(perfil, str) else None, emocion) if c]
    ref = next((str(vdir / f"{c}.wav") for c in claves if (vdir / f"{c}.wav").exists()),
               str(vdir / os.environ.get("VOZ_REF", "david.wav")))
    import re as _re
    partes = [p for p in _re.split(r"(?<=[.!?¿¡])\s+", text) if p.strip()]
    trozos, buf = [], ""
    for p in partes:  # bloques de ~250 caracteres para estabilidad
        if len(buf) + len(p) > 250 and buf:
            trozos.append(buf); buf = p
        else:
            buf = (buf + " " + p).strip()
    if buf:
        trozos.append(buf)
    import torch
    exag, cfg, tempo, pausa = estilo(emocion, text)
    if perfil == "noticiero":
        exag, cfg, tempo, pausa = NOTICIERO.get(emocion if emocion in NOTICIERO else "agil")
    wavs = []
    for n, t in enumerate(trozos):
        # Toma estable: semilla fija (misma voz en todo el video) y se repite la toma si sale rara
        # (silencios largos o cortada): duración fuera de 0,45-2,2 veces lo esperado para el texto.
        esperado = max(1.0, len(t) / 14.5)
        mejor = None
        for intento in range(3):
            torch.manual_seed(1234 + 97 * n + 7919 * intento)
            w = _CB.generate(t, language_id=lang, audio_prompt_path=ref, exaggeration=exag, cfg_weight=cfg)
            w = corta_cola(recorta_silencio(w, _CB.sr), _CB.sr)
            r = w.shape[-1] / _CB.sr / esperado
            if mejor is None or abs(r - 1) < abs(mejor[1] - 1):
                mejor = (w, r)
            if 0.45 <= r <= 2.2:
                break
            print(f"  toma {intento + 1} rara ({r:.2f}x): se repite", flush=True)
        wavs.append(mejor[0]); wavs.append(torch.zeros(1, int(_CB.sr * pausa)))
    wav = str(mp3) + ".wav"
    import soundfile as sf  # torchaudio nuevo exige torchcodec; soundfile no
    sf.write(wav, torch.cat(wavs, dim=1).squeeze(0).cpu().numpy(), _CB.sr)
    presencia = "equalizer=f=4500:t=q:w=1.4:g=2," if perfil == "noticiero" else ""
    estudio = (f"atempo={tempo}," if abs(tempo - 1) > 0.005 else "") + presencia + ("highpass=f=80,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.5:g=1.5,"
               "deesser=i=0.3,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150:makeup=1.5,"
               "loudnorm=I=-16:TP=-1.5:LRA=7")
    run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", estudio, "-ar", "44100",
         "-c:a", "libmp3lame", "-b:a", "160k", str(mp3)])
    os.remove(wav)
    dur = duration(mp3)
    chars = list(text)
    w = [0.6 if c == " " else (4.0 if c in ".!?" else (2.0 if c in ",;:" else 1.0)) for c in chars]
    k = dur * 0.97 / sum(w)
    st, en, tt = [], [], 0.0
    for x in w:
        st.append(tt); tt += x * k; en.append(tt)
    save_json({"characters": chars, "character_start_times_seconds": st,
               "character_end_times_seconds": en}, align)


def edge_scene(text, mp3, align):
    import asyncio
    import edge_tts

    async def go():
        com = edge_tts.Communicate(text, EDGE_VOICE, rate=EDGE_RATE, boundary="WordBoundary")
        words = []
        with open(mp3, "wb") as f:
            async for ch in com.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    words.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
        return words

    words = asyncio.run(go())
    chars, st, en = [], [], []
    for i, (s, e, w) in enumerate(words):
        step = (e - s) / max(1, len(w))
        for k, c in enumerate(w):
            chars.append(c); st.append(s + k * step); en.append(s + (k + 1) * step)
        if i + 1 < len(words):
            chars.append(" "); st.append(e); en.append(words[i + 1][0])
    save_json({"characters": chars, "character_start_times_seconds": st,
               "character_end_times_seconds": en}, align)


def main():
    proj = Path(sys.argv[1])
    mock = "--mock" in sys.argv
    g = load_json(proj / "guion.json")
    lang = g["lang"]
    out = proj / "audio"
    out.mkdir(exist_ok=True)
    escenas = g["escenas"]
    motor = os.environ.get("TTS_MOTOR", "piper")
    if motor not in ("piper", "chatterbox", "edge"):
        sys.exit(f"TTS_MOTOR desconocido: {motor} (usa piper, chatterbox o edge; todo gratis).")
    for i, e in enumerate(escenas):
        mp3, align = out / f"{e['id']}.mp3", out / f"{e['id']}.align.json"
        if mp3.exists() and align.exists():
            print(f"= {e['id']} (ya existe)")
            continue
        if mock:
            mock_scene(e["texto"], mp3, align)
        elif motor == "piper":
            piper_scene(e["texto"], mp3, align)
        elif motor == "chatterbox":
            emo = e.get("emocion") or MAPA_ID.get(e["id"].split("-")[0]) or ("agil" if g.get("tipo") == "short" else None)
            chatterbox_scene(e["texto"], mp3, align, lang, emo, g.get("estilo"))
        elif motor == "edge":
            edge_scene(e["texto"], mp3, align)
        print(f"+ {e['id']}")


if __name__ == "__main__":
    main()
