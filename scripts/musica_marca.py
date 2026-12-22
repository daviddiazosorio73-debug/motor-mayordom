"""Música original de marca para Shorts (generada; sin derechos de terceros ni reclamos de Content ID).

Base científica (orden del Fundador, 9-dic-2026: «usa la ciencia para escoger la mejor opción»):
  · Modo MAYOR + tempo RÁPIDO (> 94 BPM) refuerzan la intención de compra vía actitud hacia la marca
    (Liu, Abolhasani y Hang, European Journal of Marketing 2022, doi:10.1108/EJM-01-2021-0017).
  · Tempo rápido sube la activación (arousal) y la búsqueda de variedad (Frontiers in Psychology 2023,
    doi:10.3389/fpsyg.2023.1236006): útil para recorrer un catálogo.
  · En modo mayor el tempo no resta eficacia en ventas (el «efecto Milliman» del tempo lento desaparece).
  · Gancho desde el segundo 0 (sin intro): la retención de un Short se decide al inicio.

Dos identidades DISTINTAS:
  sankys      → consumidor final: pop-house tropical, 124 BPM, mayor brillante, marimba + palmas + bombo 4/4.
  tecnologia  → B2B confiable: electrónica corporativa, 104 BPM, mayor cálido, arpegio sintetizado + caja 2 y 4.
Cada Short varía tonalidad, progresión y motivo (semilla), pero conserva la firma de su marca.
"""
import random
import wave
import zlib

import numpy as np

SR = 44100

ESTILOS = {
    "sankys": {"bpm": 124, "tonos": [57, 60, 62],            # La, Do, Re mayor (brillantes)
               "progs": [[0, 7, 9, 5], [0, 5, 9, 7], [9, 5, 0, 7]], "bombo": "4x4", "lead": "marimba", "arpegio": False},
    "tecnologia": {"bpm": 104, "tonos": [51, 53, 55],        # Mi bemol, Fa, Sol mayor (cálidos)
                   "progs": [[0, 9, 5, 7], [0, 4, 5, 7], [5, 7, 0, 9]], "bombo": "1y3", "lead": "pluck", "arpegio": True},
}
MAYOR = [0, 2, 4, 5, 7, 9, 11]
# Tema principal de cada marca = la muestra 1 aprobada por el Fundador (9-dic-2026); sale en el 60 % de los Shorts
# y el resto son variaciones al azar. Autoría a nombre del Fundador (metadatos del MP4 y crédito en la descripción).
PRINCIPAL = 0.6
SEMILLA_PRINCIPAL = "demo1"
AUTOR = "David Díaz Osorio"
TITULO = {"sankys": "Sankys · Tema principal", "tecnologia": "Tecno Log IA · Tema principal"}


def metadatos(estilo):
    """Argumentos de ffmpeg con la autoría de la música (y del video)."""
    return ["-metadata", f"composer={AUTOR}", "-metadata", f"artist={AUTOR}",
            "-metadata", f"copyright=© 2026 {AUTOR}. Música original.", "-metadata", f"comment={TITULO[estilo]}"]


def credito(estilo):
    return f"🎵 Música original «{TITULO[estilo]}» · Autor: {AUTOR}"

PENTA = [0, 2, 4, 7, 9]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _kick(n):
    t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)


def _clap(n, rnd):
    t = np.arange(n) / SR
    ruido = rnd.standard_normal(n)
    ruido = np.diff(np.concatenate([[0], ruido]))  # más brillante
    env = np.exp(-t * 22) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) * 30) * (t > 0.012)
    return 0.22 * ruido * env + 0.3 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)


def _hat(n, rnd):
    t = np.arange(n) / SR
    r = rnd.standard_normal(n)
    r = np.diff(np.concatenate([[0], np.diff(np.concatenate([[0], r]))]))
    return r * np.exp(-t * 90) * 0.06


def _saw(f, n, armonicos=8):
    t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, armonicos + 1))


def _sq(f, n, armonicos=5):
    t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 2 * armonicos, 2))


def _marimba(f, n):
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 18)) * np.exp(-t * 9)


def _pluck(f, n):
    t = np.arange(n) / SR
    return _sq(f, n, 4) * np.exp(-t * 14) * 0.6


def _poner(buf, x, i):
    if i >= len(buf):
        return
    m = min(len(x), len(buf) - i)
    buf[i:i + m] += x[:m]


def generar(ruta, dur, semilla, estilo="sankys"):
    E = ESTILOS[estilo]
    if semilla != SEMILLA_PRINCIPAL and random.Random(f"p-{semilla}").random() < PRINCIPAL:
        semilla = SEMILLA_PRINCIPAL
    rnd = random.Random(f"{estilo}-{semilla}")
    nr = np.random.default_rng(zlib.crc32(f"{estilo}-{semilla}".encode()))
    bpm = E["bpm"]; tono = rnd.choice(E["tonos"]); prog = rnd.choice(E["progs"])
    beat = 60 / bpm; paso = beat / 4                         # semicorchea
    N = int(SR * (dur + 0.5))
    drums, bajo, pad, lead = (np.zeros(N) for _ in range(4))
    side = np.ones(N)                                          # ducking del bombo (sidechain)
    n_pasos = int(dur / paso) + 2
    # motivo de 2 compases que se repite (memorable), notas de la pentatónica mayor
    motivo = []
    for s in range(32):
        if s % 2 == 0 and rnd.random() < 0.72 or s % 8 == 0:
            motivo.append((s, rnd.choice(PENTA) + rnd.choice([12, 12, 24])))
    for s in range(n_pasos):
        i = int(s * paso * SR)
        compas = (s // 16) % 4
        raiz = tono + prog[compas] - 12
        b = s % 16
        # batería
        if (E["bombo"] == "4x4" and b % 4 == 0) or (E["bombo"] == "1y3" and b in (0, 8, 10)):
            _poner(drums, _kick(int(0.35 * SR)) * 0.95, i)
            k = max(0, min(int(0.22 * SR), N - i)); duck = 1 - 0.55 * np.exp(-np.arange(k) / SR * 12)
            side[i:i + k] = np.minimum(side[i:i + k], duck)
        if b in (4, 12):
            _poner(drums, _clap(int(0.25 * SR), nr) * (0.55 if E["bombo"] == "4x4" else 0.7), i)
        if (E["bombo"] == "4x4" and b % 4 == 2) or (E["bombo"] == "1y3" and b % 2 == 1):
            _poner(drums, _hat(int(0.08 * SR), nr) * (1.0 if b % 4 == 2 else 0.6), i)
        # bajo: corcheas en contratiempo (bombeo)
        if b % 2 == 0 and (E["bombo"] != "4x4" or b % 4 == 2 or b == 0):
            n = int(paso * 2 * SR * 0.9)
            _poner(bajo, _saw(hz(raiz), n, 6) * _env(n, 0.005, 0.18) * 0.35, i)
        # acorde (pad) al inicio de cada compás
        if b == 0:
            n = int(16 * paso * SR)
            tri = [0, 4, 7] if prog[compas] in (0, 5, 7) else [0, 3, 7]   # vi → menor relativo
            acorde = sum(_saw(hz(raiz + 12 + x) * (1 + d), n, 4) for x in tri for d in (-0.003, 0.003))
            _poner(pad, acorde * np.minimum(1, np.arange(n) / SR / 0.05) * 0.05, i)
        # arpegio (Tecno Log IA)
        if E["arpegio"]:
            tri = [0, 4, 7, 12] if prog[compas] in (0, 5, 7) else [0, 3, 7, 12]
            n = int(paso * SR * 1.5)
            _poner(lead, _pluck(hz(raiz + 24 + tri[s % 4]), n) * 0.22, i)
        # melodía gancho
        for (pm, nota) in motivo:
            if pm == s % 32 and not (E["arpegio"] and s % 32 >= 16):
                f = hz(tono + nota)
                n = int(0.5 * SR)
                voz = _marimba(f, n) * 0.33 if E["lead"] == "marimba" else _pluck(f * 2, n) * 0.3
                _poner(lead, voz, i)
    mezcla = drums + side * (bajo + pad) + lead * (0.6 + 0.4 * side)
    mezcla = mezcla[: int(SR * dur)]
    a = np.exp(-2 * np.pi * 8000 / SR)                        # paso bajo suave (~8 kHz): menos estridente
    try:
        from scipy.signal import lfilter
        mezcla = lfilter([1 - a], [1, -a], mezcla)
    except ImportError:
        pass
    mezcla /= np.abs(mezcla).max() + 1e-9
    mezcla = np.tanh(mezcla * 2.2) / np.tanh(2.2)            # compresión suave: más presencia en el celular
    mezcla *= 0.85                                            # −1,4 dBFS de pico
    f = int(0.03 * SR); mezcla[:f] *= np.linspace(0, 1, f)   # sin intro: suena desde el inicio
    f = int(0.9 * SR); mezcla[-f:] *= np.linspace(1, 0, f)
    with wave.open(str(ruta), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mezcla * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    import sys
    generar(sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "sankys")
