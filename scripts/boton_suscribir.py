"""Botón de suscripción animado en TODOS los videos y Shorts de todos los canales (orden del Fundador, 1-dic-2026).

Botón rojo «SUSCRÍBETE» + campana; tras el «clic» pasa a gris «SUSCRITO ✓». Aparece al inicio y al final
(y a la mitad en largos de más de 3 min). Lo usan render.py (motor) y tecnologia_gen.py (Tecno Log IA).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TXT = {"es": ("SUSCRÍBETE", "SUSCRITO"), "pt": ("INSCREVA-SE", "INSCRITO"),
       "it": ("ISCRIVITI", "ISCRITTO"), "en": ("SUBSCRIBE", "SUBSCRIBED"), "fr": ("ABONNEZ-VOUS", "ABONNÉ")}
ROJO, GRIS = (230, 33, 23), (96, 96, 96)


def _fuente(px):
    try:
        from common import font_path
        return ImageFont.truetype(font_path(True, Path(__file__).resolve().parent.parent), px)
    except (Exception, SystemExit):
        return ImageFont.load_default(px)


def _campana(d, cx, cy, r, col):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 240))
    b = r * 0.55
    d.pieslice([cx - b, cy - b * 1.15, cx + b, cy + b * 0.85], 180, 360, fill=col)
    d.rectangle([cx - b, cy - b * 0.15, cx + b, cy + b * 0.45], fill=col)
    d.rectangle([cx - b * 1.25, cy + b * 0.45, cx + b * 1.25, cy + b * 0.62], fill=col)
    d.ellipse([cx - b * 0.28, cy + b * 0.66, cx + b * 0.28, cy + b * 1.12], fill=col)


def pngs(W, H, lang, carpeta, y_rel=None, escala=1.0):
    """Crea boton_rojo.png y boton_gris.png del tamaño del cuadro (transparentes). Devuelve (rojo, gris)."""
    t1, t2 = TXT.get((lang or "es")[:2], TXT["es"])
    vertical = H > W
    esc = (W if vertical else H) / 1080
    bh = int((118 if vertical else 96) * esc * escala)
    f = _fuente(int(bh * 0.46))
    salida = []
    for txt, col in ((t1, ROJO), (t2, GRIS)):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        tw = d.textlength(txt, font=f)
        bw = int(tw + bh * 1.1)
        gap, r = int(bh * 0.25), bh // 2
        total = bw + gap + 2 * r
        if vertical:  # Shorts: centrado, bajo los subtítulos y lejos de los botones de YouTube (derecha y abajo)
            x0, y0 = (W - total) // 2 - int(40 * esc), int(H * (y_rel if y_rel is not None else 0.69))
        else:  # largos: abajo a la derecha, sobre la franja de subtítulos
            x0, y0 = W - total - int(60 * esc), H - bh - int(250 * esc)
        d.rounded_rectangle([x0 + 6, y0 + 8, x0 + bw + 6, y0 + bh + 8], r, fill=(0, 0, 0, 110))  # sombra
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], r, fill=col + (255,))
        d.text((x0 + (bw - tw) / 2, y0 + bh / 2), txt, font=f, fill=(255, 255, 255, 255), anchor="lm")
        _campana(d, x0 + bw + gap + r, y0 + bh / 2, r, col + (255,))
        p = Path(carpeta) / ("boton_rojo.png" if col == ROJO else "boton_gris.png")
        img.save(p)
        salida.append(p)
    return tuple(salida)


def ventanas(dur, vertical):
    """[(inicio, fin)] en segundos. Cada ventana: 2,3 s rojo y luego gris («clic»)."""
    if vertical or dur < 60:
        v = [(1.5, 5.0)]
        if dur > 12:
            v.append((dur - 4.5, dur - 0.6))
    else:
        v = [(8.0, 14.0)]
        if dur > 180:
            v.append((dur / 2, dur / 2 + 6.0))
        v.append((dur - 26.0, dur - 20.0))
    return [(a, b) for a, b in v if 0 <= a < b <= dur]


def filtro(entrada, idx_rojo, idx_gris, dur, vertical, salida):
    """Cadena de filtros ffmpeg: [entrada] + botones -> [salida]. idx_* = índice de la entrada -loop 1 del PNG."""
    rojo = "+".join(f"between(t,{a:.2f},{a + 2.3:.2f})" for a, b in ventanas(dur, vertical)) or "0"
    gris = "+".join(f"between(t,{a + 2.3:.2f},{b:.2f})" for a, b in ventanas(dur, vertical)) or "0"
    return (f"[{entrada}][{idx_rojo}:v]overlay=0:0:shortest=1:enable='{rojo}'[bs1];"
            f"[bs1][{idx_gris}:v]overlay=0:0:shortest=1:enable='{gris}'[{salida}]")
