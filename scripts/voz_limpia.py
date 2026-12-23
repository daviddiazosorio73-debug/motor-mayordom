"""Limpia la referencia de la voz del Fundador (ruido, fondo, eco leve) y compara el clon antes y después.
Pasos:  limpiar  → crea voces/limpia.wav (DeepFilterNet ya aplicado en voces/deep.wav) con el mejor tramo de ~14 s
        probar   → misma frase con la referencia actual y con la limpia; mide ruido y parecido con la voz original.
Nunca escribe la referencia sin cifrar fuera de voces/ (carpeta que no se sube). El Fundador aprueba antes de reemplazar."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

V = Path("voces")
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


def niveles(p):
    x, sr = sf.read(p, dtype="float32")
    x = x.mean(axis=1) if x.ndim > 1 else x
    n = int(sr * 0.03)
    r = np.sqrt(np.mean(x[: len(x) // n * n].reshape(-1, n) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(r)
    voz, fondo = np.percentile(db, 85), np.percentile(db, 5)
    return {"seg": round(len(x) / sr, 1), "voz_db": round(float(voz), 1), "fondo_db": round(float(fondo), 1),
            "senal_ruido_db": round(float(voz - fondo), 1), "pico": round(float(np.abs(x).max()), 2)}


def limpiar():
    ff("-i", V / "deep.wav", "-af", "highpass=f=75,loudnorm=I=-20:TP=-2:LRA=9", "-ar", "24000", "-ac", "1", V / "todo.wav")
    x, sr = sf.read(V / "todo.wav", dtype="float32")
    n = int(sr * 0.03)
    db = 20 * np.log10(np.sqrt(np.mean(x[: len(x) // n * n].reshape(-1, n) ** 2, axis=1) + 1e-12))
    voz = db > np.percentile(db, 85) - 25
    largo = min(len(voz), int(14 / 0.03))  # Chatterbox usa los primeros ~10 s: que sean los mejores
    mejor, nota = 0, -1e9
    for i in range(0, max(1, len(voz) - largo + 1), 5):
        if i and voz[max(0, i - 6): i].any():
            continue  # empezar en una pausa, no a mitad de palabra
        s = voz[i: i + int(10 / 0.03)].mean() * 10 - abs(db[i: i + largo][voz[i: i + largo]].std() - 6) * 0.1
        if s > nota:
            mejor, nota = i, s
    y = x[mejor * n: (mejor + largo) * n].copy()
    f = int(sr * 0.02)
    y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    sf.write(V / "limpia.wav", y, sr)
    print("original", niveles(V / "david.wav")); print("limpia", niveles(V / "limpia.wav"), "desde", round(mejor * 0.03, 1), "s")


ESTUDIO = ("highpass=f=80,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.5:g=1.5,"
           "deesser=i=0.3,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150:makeup=1.5,loudnorm=I=-16:TP=-1.5:LRA=7")
LIMPIO = "highpass=f=80,afftdn=nr=12:nf=-50:tn=1,agate=threshold=0.008:ratio=2.5:range=0.06:attack=5:release=180," + ESTUDIO.split(",", 1)[1]


def probar():
    import librosa
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    try:
        m = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model="v3")
    except TypeError:
        m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    emb = lambda p: m.ve.embeds_from_wavs([librosa.load(p, sr=16000)[0]], sample_rate=16000).mean(axis=0)
    base = emb(V / "david.wav")
    texto = ("¿Y si Dios nunca quiso tu dinero, sino tu corazón? Hoy vamos a abrir la Biblia con calma. "
             "Lo que vas a escuchar puede cambiar la manera en que administras todo lo que tienes.")
    Path("muestras").mkdir(exist_ok=True)
    R = {"referencia_actual": niveles(V / "david.wav"), "referencia_limpia": niveles(V / "limpia.wav")}
    for nom, ref, cad in (("A_actual", "david.wav", ESTUDIO), ("B_limpia", "limpia.wav", LIMPIO)):
        torch.manual_seed(1234)
        w = m.generate(texto, language_id="es", audio_prompt_path=str(V / ref), exaggeration=0.5, cfg_weight=0.5)
        sf.write(V / "x.wav", w.squeeze(0).cpu().numpy(), m.sr)
        ff("-i", V / "x.wav", "-af", cad, "-ar", "44100", V / "y.wav")
        ff("-i", V / "y.wav", "-b:a", "192k", f"muestras/{nom}.mp3")
        e = emb(V / "x.wav")
        R[nom] = {**niveles(V / "y.wav"), "parecido": round(float(np.dot(base, e) / np.linalg.norm(base) / np.linalg.norm(e)), 3)}
    Path("muestras/medidas.json").write_text(json.dumps(R, ensure_ascii=False, indent=1))
    print(json.dumps(R, ensure_ascii=False, indent=1))


{"limpiar": limpiar, "probar": probar}[sys.argv[1]]()
