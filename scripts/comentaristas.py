"""Comentaristas más destacados de un canal (pedido del Fundador, 20-dic-2026, short de los 100 suscriptores).

Cuenta comentarios y respuestas por persona en todos los videos del canal (commentThreads con
allThreadsRelatedToChannelId; 1 unidad por página), sin contar al propio canal. Orden: más comentarios,
luego más likes recibidos. Escribe diag/<canal>-comentaristas.md. Solo lectura: no publica nada.
Uso: python scripts/comentaristas.py mayordom [n]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from runner import token_file  # noqa: E402
from upload import service  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def latino(t):
    """Igual que top10_noticiero.latino (sin importar PIL): solo alfabeto latino, sin @ ni #."""
    t = "".join(c for c in (t or "") if ord(c) < 0x250 or c in "…’‘“”–—")
    t = re.sub(r"[#@]\S+", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -|·:")
    return t if sum(c.isalpha() for c in t) >= 3 else ""


def main():
    canal = sys.argv[1] if len(sys.argv) > 1 else "mayordom"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    cfg = json.loads((ROOT / "canales.json").read_text())[canal]
    if not token_file(canal, cfg):
        sys.exit("Falta la llave del canal")
    yt = service(canal)
    propio = cfg.get("youtube_id")
    gente, tok, paginas = {}, None, 0

    def suma(s):
        cid = (s.get("authorChannelId") or {}).get("value")
        if not cid or cid == propio:
            return
        p = gente.setdefault(cid, {"nombre": s.get("authorDisplayName", ""), "comentarios": 0, "likes": 0,
                                   "primero": s.get("publishedAt", "")})
        p["comentarios"] += 1
        p["likes"] += int(s.get("likeCount", 0) or 0)
        p["primero"] = min(p["primero"], s.get("publishedAt", "") or p["primero"])

    while paginas < 50:
        r = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=propio, maxResults=100,
                                     textFormat="plainText", pageToken=tok).execute()
        paginas += 1
        for it in r.get("items", []):
            suma(it["snippet"]["topLevelComment"]["snippet"])
            for rep in (it.get("replies") or {}).get("comments", []):
                suma(rep["snippet"])
        tok = r.get("nextPageToken")
        if not tok:
            break
    orden = sorted(gente.values(), key=lambda p: (-p["comentarios"], -p["likes"], p["primero"]))
    lineas = [f"# Comentaristas destacados · {canal}", "",
              f"Personas distintas: {len(gente)} · páginas leídas: {paginas}", "",
              "| # | Nombre | Nombre para voz | Comentarios | Likes | Primer comentario |", "|---|---|---|---|---|---|"]
    for i, p in enumerate(orden[:n], 1):
        voz = latino(p["nombre"].lstrip("@").replace("-", " ").replace("_", " "))
        lineas.append(f"| {i} | {p['nombre']} | {voz} | {p['comentarios']} | {p['likes']} | {p['primero'][:10]} |")
    out = ROOT / "diag" / f"{canal}-comentaristas.md"
    out.write_text("\n".join(lineas) + "\n")
    print(out.read_text())


if __name__ == "__main__":
    main()
