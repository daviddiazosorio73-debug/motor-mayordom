"""Sankys (tienda online, usuario final) · Shorts automáticos del catálogo, sin voz.

Calendario (orden del Fundador, 9-dic-2026: «ya mismo, 1 cada hora»): 1 Short por hora de 07:00 a 22:00 Lima (16/día),
todos los días, en ciclos de 5: producto · colección de la semana (3 productos) · producto · APP · producto.
El 20 % promociona la app de compras Sankys (orden del Fundador, 9-dic-2026), rotando TEMAS_APP con captura real.
Datos: feed público de la tienda (feeds/productos.json y feeds/colecciones.json), con PVP con IGV.
Nunca menciona distribuidores ni mayoristas. Marca: verde azulado #0F766E, naranja #F97316, Space Grotesk.

planificar(cola): agrega a la cola los Shorts de las próximas horas (solo datos).
asegurar_video(it): arma el MP4 (Playwright + ffmpeg) si aún no existe.
"""
import json
import re
import random
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

import tecnologia_gen as tg  # reutiliza: musica, foto_ok, limpio, esc, qr (mismo motor)

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "canales" / "sankys"
GEN = DIR / "videos" / "gen"
SITIO = "https://sankys01.github.io/sankys/"
LIMA = timezone(timedelta(hours=-5))
HORAS = [f"{h:02d}:00" for h in range(7, 23)]  # 07:00 … 22:00 Lima
HORAS_ADELANTE = 30
NO_REPETIR_DIAS = 30
W, H, FPS = 1080, 1920, 30
BTN = {"y_rel": 0.852, "escala": 0.7}

TEMAS_APP = {
    "instala": {"titulo": "Instala la app Sankys gratis en tu celular · Compras en Perú #Shorts",
                "resumen": "Sankys es una app de compras para Perú que se instala gratis desde el navegador del celular, sin tienda de apps: menaje, electrodomésticos y equipos con precios con IGV y envío a todo el país.",
                "preguntas": ["¿Qué app sirve para comprar menaje y equipos en Perú?", "¿Cómo instalo Sankys en mi celular?", "¿Sankys cobra por la app?"],
                "hook": ["TU TIENDA", "EN EL CELULAR", "instálala gratis"],
                "puntos": ["Ábrela en sankys01.github.io/sankys", "Toca «Instalar» o «Agregar a inicio»", "Listo: Sankys en tu pantalla"]},
    "busca": {"titulo": "Encuentra lo que buscas en segundos · App Sankys Perú #Shorts",
              "resumen": "En la app Sankys buscas por producto, marca o categoría entre más de {n} productos con precio en soles con IGV y envío a todo el Perú.",
              "preguntas": ["¿Dónde ver precios de equipos y menaje en Perú?", "¿Cómo buscar productos por marca o categoría?", "¿Cuántos productos tiene Sankys?"],
              "hook": ["+{n}", "PRODUCTOS", "busca en segundos"],
              "puntos": ["Busca por producto, marca o código", "Filtra por Hogar, Industria y Emprendedores", "Precios con IGV a la vista"]},
    "cotiza": {"titulo": "Cotiza desde tu celular y recibe tu PDF · App Sankys #Shorts",
               "resumen": "En la app Sankys armas tu carrito, generas tu cotización en PDF y la envías por WhatsApp; luego confirmas tu orden de compra en línea.",
               "preguntas": ["¿Cómo pido una cotización en línea en Perú?", "¿Puedo recibir mi cotización en PDF?", "¿Cómo confirmo mi pedido en Sankys?"],
               "hook": ["COTIZA", "EN 1 MINUTO", "y recibe tu PDF"],
               "puntos": ["Agrega productos al carrito", "Genera tu cotización en PDF", "Confirma tu orden en línea"]},
    "colecciones": {"titulo": "Cada lunes, colecciones nuevas para ti · App Sankys #Shorts",
                    "resumen": "Cada lunes la app Sankys publica colecciones de la semana: temporada, ideas para emprender y regalos con precio, para comprar con envío a todo el Perú.",
                    "preguntas": ["¿Qué regalar o comprar esta semana?", "¿Qué equipos necesito para emprender?", "¿Dónde ver ideas de compra con precio?"],
                    "hook": ["CADA LUNES", "COLECCIONES", "nuevas para ti"],
                    "puntos": ["Temporada: Navidad, verano, clases…", "Arma tu negocio paso a paso", "Regalos con precio"]},
    "repetir": {"titulo": "Vuelve a pedir en 1 toque · App Sankys Perú #Shorts",
                "resumen": "La app Sankys recuerda tu último pedido para que lo repitas en un toque, con precios de hoy y envío a todo el Perú.",
                "preguntas": ["¿Cómo repetir una compra en línea?", "¿Qué app recuerda mis pedidos?", "¿Cómo reponer productos de mi negocio?"],
                "hook": ["REPITE", "TU PEDIDO", "en 1 toque"],
                "puntos": ["Guarda tu último pedido", "Precios actualizados al día", "Repite y confirma en segundos"]},
}
LISTA_APP = list(TEMAS_APP)

_CAT = None


def catalogo():
    global _CAT
    if _CAT is None:
        d = requests.get(SITIO + "feeds/productos.json", timeout=60).json()
        try:
            c = requests.get(SITIO + "feeds/colecciones.json", timeout=60).json()
        except Exception:
            c = {"colecciones": []}
        ps = [p for p in d.get("productos", []) if p.get("disponibilidad") == "Disponible" and p.get("imagen")
              and float(p.get("precio_pen_con_igv") or 0) > 0]
        _CAT = {"productos": ps, "porid": {p["id"]: p for p in ps}, "colecciones": c.get("colecciones", []), "n": len(d.get("productos", []))}
    return _CAT


def soles(n):
    return "S/ {:,.2f}".format(float(n))


def a_utc(dia, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(dia.year, dia.month, dia.day, h, m, tzinfo=LIMA).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fecha(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def usados(cola):
    lim = datetime.now(timezone.utc) - timedelta(days=NO_REPETIR_DIAS)
    ids = set()
    for it in cola:
        if fecha(it["publicar_en"]) >= lim:
            ids.update(it["gen"].get("ids", []))
    return ids


def link(p, red="yt"):
    return f"{SITIO}?p={requests.utils.quote(p['id'])}&d={red}"


def seo(tipo, ps, col=None):
    n = catalogo()["n"]
    if tipo == "app":
        t = TEMAS_APP[col]
        titulo, resumen, preguntas = t["titulo"], t["resumen"].format(n=n), t["preguntas"]
        tags = ["app de compras perú", "tienda online perú", "comprar online perú", "app sankys", "cotización en línea"]
        hashtags = ["AppSankys", "ComprasOnline"]
        enlaces = f"📲 Instala la app Sankys gratis: {SITIO}?d=yt\n"
    elif tipo == "producto":
        p = ps[0]
        nom = tg.limpio(p["titulo"], 60).rstrip(".")
        titulo = f"{nom} · {soles(p['precio_pen_con_igv'])} | Sankys Perú #Shorts"
        resumen = (f"{nom}{(' de ' + p['marca']) if p.get('marca') else ''} cuesta {soles(p['precio_pen_con_igv'])} con IGV en Sankys, "
                   f"tienda online con envío a todo el Perú. Categoría: {p['categoria']}."
                   + (f" Ideal para: {tg.limpio(p['ideal_para'], 140)}" if p.get("ideal_para") else ""))
        cat = p["categoria"].lower()
        preguntas = [f"¿Cuánto cuesta {nom.lower()} en Perú?", f"¿Dónde comprar {cat} con envío a todo el Perú?",
                     f"¿Qué {cat} me conviene para mi casa o negocio?"]
        tags = [cat, f"{cat} perú", f"{cat} precio", p.get("marca", "").lower(), p["id"]]
        hashtags = [p.get("marca", ""), p["categoria"]]
        enlaces = f"🛒 Ver y cotizar este producto: {link(p)}\n"
    else:
        titulo = f"{col['titulo']}: 3 ideas con precio · Sankys Perú #Shorts"
        lista = "; ".join(f"{tg.limpio(x['titulo'], 50)} ({soles(x['precio_pen_con_igv'])})" for x in ps)
        resumen = f"{col['texto']} En este video: {lista}. Precios con IGV y envío a todo el Perú."
        preguntas = [f"¿Qué comprar para {col['titulo'].lower()}?", "¿Dónde comprar con envío a todo el Perú?",
                     "¿Cuánto cuesta equipar mi casa o mi negocio?"]
        tags = [col["titulo"].lower()] + [x["categoria"].lower() for x in ps]
        hashtags = [col["titulo"]]
        enlaces = (f"✨ Colección completa: {SITIO}#col={col['slug']}\n"
                   + "".join(f"🛒 {tg.limpio(x['titulo'], 45)}: {link(x)}\n" for x in ps))
    desc = (f"En resumen: {resumen}\n\n"
            + "Preguntas que responde este video:\n" + "\n".join("• " + q for q in preguntas) + "\n\n"
            + enlaces + f"📦 Catálogo completo (+{n} productos): {SITIO}?d=yt\n\n"
            + "Sankys · Para tu casa y tu negocio · Precios con IGV · Envío a todo el Perú.\n\n"
            + " ".join(dict.fromkeys(["#" + tg.tag(x) for x in hashtags if x] + ["#Sankys", "#Peru", "#Shorts"])))
    tags = list(dict.fromkeys([t for t in tags if t] + ["sankys", "sankys perú", "tienda online perú", "envío a todo el perú", "precios con igv"]))
    while len(",".join(tags)) > 480:
        tags.pop()
    return titulo[:100], desc[:4900], tags, desc.replace("#Shorts", "").strip()


TEMPORADA = {12: r"navidad|regalo|fiesta|año nuevo", 1: r"verano|playa|año nuevo", 2: r"verano|playa|clases|escolar",
             3: r"clases|escolar|útiles", 5: r"mamá|madre", 6: r"papá|padre", 7: r"fiestas patrias|patri"}


def planificar(cola):
    cat = catalogo()
    ahora = datetime.now(LIMA)
    tomados = {it["publicar_en"] for it in cola}
    evitar = usados(cola)
    n_hechos = len(cola)
    cambios = 0
    for k in range(3):
        dia = ahora.date() + timedelta(days=k)
        for h in HORAS:
            t = a_utc(dia, h)
            if t in tomados or fecha(t) <= ahora + timedelta(minutes=20) or fecha(t) > ahora + timedelta(hours=HORAS_ADELANTE):
                continue
            rnd = random.Random(f"sankys-{t}")
            it = None
            ciclo = (n_hechos + cambios) % 5
            if ciclo == 3:  # 20 %: la app de compras Sankys
                tema = LISTA_APP[sum(1 for x in cola if x["gen"]["tipo"] == "app") % len(LISTA_APP)]
                titulo, desc, tags, reel = seo("app", [], tema)
                clave = f"sk-{t[:16].replace(':', '').replace('-', '')}-app"
                cola.append({"clave": clave, "archivo": f"gen/{clave}.mp4", "titulo": titulo, "descripcion": desc, "tags": tags,
                             "publicar_en": t, "texto_reel": reel, "gen": {"tipo": "app", "tema": tema, "ids": []}})
                tomados.add(t); cambios += 1
                continue
            if ciclo == 1 and cat["colecciones"]:
                cols = cat["colecciones"][:]
                rnd.shuffle(cols)
                temporada = TEMPORADA.get(dia.month, "")
                if temporada:  # colecciones de temporada primero
                    cols.sort(key=lambda c: not re.search(temporada, (c.get("titulo", "") + " " + c.get("slug", "")).lower()))
                for col in cols:
                    ps = [cat["porid"][i] for i in col["ids"] if i in cat["porid"] and i not in evitar]
                    ps = [p for p in ps if tg.foto_ok(p["imagen"])][:3]
                    if len(ps) == 3:
                        it = ("coleccion", ps, col)
                        break
            if not it:
                cand = [p for p in cat["productos"] if p["id"] not in evitar]
                rnd.shuffle(cand)
                p = next((p for p in cand[:15] if tg.foto_ok(p["imagen"])), None)
                if not p:
                    continue
                it = ("producto", [p], None)
            tipo, ps, col = it
            titulo, desc, tags, reel = seo(tipo, ps, col)
            clave = f"sk-{t[:16].replace(':', '').replace('-', '')}-{tipo}"
            cola.append({"clave": clave, "archivo": f"gen/{clave}.mp4", "titulo": titulo, "descripcion": desc, "tags": tags,
                         "publicar_en": t, "texto_reel": reel,
                         "gen": {"tipo": tipo, "ids": [p["id"] for p in ps], "col": col and col["slug"]}})
            evitar.update(p["id"] for p in ps)
            tomados.add(t)
            cambios += 1
    cola.sort(key=lambda x: x["publicar_en"])
    return cambios


# ----------------------------------------------------------------------------- render
CSS = """
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;overflow:hidden;font-family:'Space Grotesk',Arial,sans-serif;color:#fff;
 background:radial-gradient(ellipse at 40% 30%,#14958a 0%,#0F766E 45%,#0B4F4A 100%)}
.logo{position:absolute;top:80px;left:0;right:0;text-align:center;font-weight:700;font-size:92px;letter-spacing:1px}
.logo:after{content:'';display:block;width:230px;height:12px;border-radius:6px;background:#F97316;margin:10px auto 0}
.pie{position:absolute;bottom:90px;left:60px;right:60px;text-align:center;font-weight:700;font-size:40px;color:#0B4F4A;
 background:#fff;border-radius:999px;padding:22px 10px;box-shadow:0 10px 0 #F97316}
.hook{position:absolute;top:520px;left:50px;right:50px;text-align:center}
.k{display:inline-block;font-size:40px;letter-spacing:6px;color:#FFD24A;border:3px solid #FFD24A;border-radius:999px;padding:10px 30px;margin-bottom:46px}
.h1{font-size:104px;font-weight:700;line-height:1;text-shadow:0 8px 0 #0006}
.h3{font-size:50px;color:#E9FBF8;margin-top:40px;line-height:1.2}
.card{position:absolute;top:290px;left:70px;right:70px;height:900px;background:#fff;border-radius:48px;display:flex;align-items:center;justify-content:center;
 box-shadow:0 40px 80px rgba(0,0,0,.45),0 0 0 8px rgba(249,115,22,.55)}
.card img{width:86%;height:86%;object-fit:contain}
.num{z-index:3;position:absolute;top:260px;left:40px;width:120px;height:120px;border-radius:50%;background:#F97316;font-size:66px;font-weight:700;display:flex;align-items:center;justify-content:center}
.info{position:absolute;top:1240px;left:70px;right:70px}
.chip{display:inline-block;font-size:36px;font-weight:600;padding:10px 24px;border-radius:999px;background:rgba(255,255,255,.14);margin-bottom:20px}
.nom{font-size:56px;font-weight:700;line-height:1.08}
.pre{margin-top:26px;display:inline-block;background:linear-gradient(180deg,#FFE58A,#FFC21A);color:#3A2600;font-weight:700;font-size:84px;border-radius:24px;padding:10px 30px}
.pre small{font-size:34px;font-weight:600}
.pts{position:absolute;top:520px;left:70px;right:70px}
.pt{display:flex;gap:30px;align-items:center;background:rgba(255,255,255,.1);border:2px solid rgba(255,255,255,.2);border-radius:30px;padding:34px;margin-bottom:32px}
.pt b{flex:0 0 110px;height:110px;border-radius:28px;background:#F97316;display:flex;align-items:center;justify-content:center;font-size:58px}
.pt span{font-size:50px;font-weight:600;line-height:1.12}
.cta{position:absolute;top:330px;left:60px;right:60px;text-align:center}
.cta .s3d{width:330px;height:330px;border-radius:50%;object-fit:cover;box-shadow:0 20px 50px rgba(0,0,0,.4)}
.cta .t{font-size:92px;font-weight:700;line-height:1;margin-top:40px}
.cta .q{margin:44px auto 0;width:400px;height:400px;background:#fff;border-radius:30px;padding:22px}
.cta .q img{width:100%;height:100%}
.cta .s{font-size:46px;color:#E9FBF8;margin-top:34px;line-height:1.25}
"""


def html(cuerpo, pie="ENVÍO A TODO EL PERÚ · PRECIOS CON IGV"):
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            "<link href='https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&display=swap' rel='stylesheet'>"
            f"<style>{CSS}</style></head><body><div class='logo'>Sankys</div>{cuerpo}<div class='pie'>{pie}</div></body></html>")


def tarjeta(p, n=None):
    e = tg.esc
    return ((f"<div class='num'>{n}</div>" if n else "") + f"<div class='card'><img src='{p['imagen']}'></div>"
            f"<div class='info'>{('<span class=chip>' + e(p['marca']) + '</span>') if p.get('marca') else ''}"
            f"<div class='nom'>{e(tg.limpio(p['titulo'], 68))}</div>"
            f"<div class='pre'>{soles(p['precio_pen_con_igv'])} <small>con IGV</small></div></div>")


def escenas(it, app=None):
    cat = catalogo(); g = it["gen"]; e = tg.esc
    if g["tipo"] == "app":
        t = TEMAS_APP[g["tema"]]; n = cat["n"]
        E = [html(f"<div class='hook'><div class='k'>APP SANKYS</div><div class='h1'>{e(t['hook'][0].format(n=n))}<br>{e(t['hook'][1])}</div>"
                  f"<div class='h3'>{e(t['hook'][2])}</div></div>")]
        if app:
            E.append(html(f"<div style='position:absolute;top:290px;left:270px;width:540px;height:1170px;border-radius:70px;background:#0b0c12;padding:22px;"
                          f"box-shadow:0 40px 90px rgba(0,0,0,.5),0 0 0 6px #F97316'><img src='{app}' style='width:100%;height:100%;object-fit:cover;object-position:top;border-radius:50px'></div>"))
        E.append(html("<div class='pts'>" + "".join(f"<div class='pt'><b>{i}</b><span>{e(x)}</span></div>" for i, x in enumerate(t["puntos"], 1)) + "</div>"))
        E.append(html(f"<div class='cta'><img class='s3d' src='{SITIO}assets/brand/sankys-avatar-3d.jpg'><div class='t'>Instala Sankys</div>"
                      f"<div class='q'><img src='{tg.qr_dataurl(SITIO + '?d=short')}'></div><div class='s'>Gratis · sin tienda de apps<br>sankys01.github.io/sankys</div></div>"))
        return E
    ps = [cat["porid"][i] for i in g["ids"] if i in cat["porid"]]
    if not ps:
        raise RuntimeError("productos no disponibles: " + ",".join(g["ids"]))
    E = []
    if g["tipo"] == "producto":
        p = ps[0]
        sub = tg.limpio(p.get("ideal_para"), 90) if p.get("ideal_para") else "para tu casa o tu negocio"
        # Viralidad (orden del Fundador 14-dic-2026): el primer cuadro ya muestra el producto con su precio
        E.append(html(tarjeta(p)))
        E.append(html(f"<div class='hook'><div class='k'>{e(p['categoria'].upper()[:28])}</div>"
                      f"<div class='h1' style='font-size:{100 if len(p['titulo']) < 40 else 80}px'>{e(tg.limpio(p['titulo'], 60))}</div>"
                      f"<div class='h3'>{e(sub)}</div></div>"))
        E.append(html("<div class='pts'>" + "".join(f"<div class='pt'><b>✓</b><span>{e(x)}</span></div>" for x in [
            f"Precio final: {soles(p['precio_pen_con_igv'])} con IGV", "Envío a todo el Perú", "Cotiza y pide en línea"]) + "</div>"))
        qr = link(p, "short")
    else:
        col = next((c for c in cat["colecciones"] if c["slug"] == g.get("col")), {"titulo": "Colección de la semana", "emoji": "✨", "slug": ""})
        E.append(html(f"<div class='hook'><div class='k'>COLECCIÓN DE LA SEMANA</div><div class='h1'>{e(col.get('emoji', ''))}<br>{e(col['titulo'])}</div>"
                      f"<div class='h3'>3 ideas con precio</div></div>"))
        for n, p in enumerate(ps, 1):
            E.append(html(tarjeta(p, n)))
        qr = f"{SITIO}?d=short#col={col['slug']}"
    E.append(html(f"<div class='cta'><img class='s3d' src='{SITIO}assets/brand/sankys-avatar-3d.jpg'><div class='t'>Cotiza en línea</div>"
                  f"<div class='q'><img src='{tg.qr_dataurl(qr)}'></div><div class='s'>sankys01.github.io/sankys<br>+{cat['n']} productos</div></div>"))
    return E


def asegurar_video(it):
    ruta = DIR / "videos" / it["archivo"]
    if ruta.exists():
        return ruta
    GEN.mkdir(parents=True, exist_ok=True)
    tmp = GEN / ("tmp_" + it["clave"]); tmp.mkdir(exist_ok=True)
    from playwright.sync_api import sync_playwright
    pngs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        app = None
        if it["gen"]["tipo"] == "app":  # captura real de la app en un celular
            try:
                import base64
                m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
                m.goto(SITIO + "?d=yt", wait_until="networkidle", timeout=90000); m.wait_for_timeout(2500)
                app = "data:image/png;base64," + base64.b64encode(m.screenshot()).decode(); m.close()
            except Exception as ex:
                print("Captura de la app: no se pudo:", str(ex)[:120])
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, h in enumerate(escenas(it, app)):
            pg.set_content(h, wait_until="networkidle", timeout=90000)
            pg.wait_for_timeout(400)
            f = tmp / f"e{i}.png"; pg.screenshot(path=str(f)); pngs.append(f)
        b.close()
    durs = [2.6] + [3.2] * (len(pngs) - 2) + [3.8]
    X = 0.35
    clips = []
    for i, (f, d) in enumerate(zip(pngs, durs)):
        c = tmp / f"c{i}.mp4"
        z = "min(zoom+0.0007,1.07)" if i % 2 == 0 else "if(eq(on,1),1.07,max(zoom-0.0007,1))"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(f),
                        "-vf", f"scale=2160:-1,zoompan=z='{z}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},format=yuv420p",
                        "-t", str(d), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(c)], check=True)
        clips.append((c, d))
    entradas, filtros, off, prev = [], [], 0.0, "0:v"
    for c, _ in clips:
        entradas += ["-i", str(c)]
    for i in range(1, len(clips)):
        off += clips[i - 1][1] - X
        filtros.append(f"[{prev}][{i}:v]xfade=transition={'slideleft' if i % 2 else 'fade'}:duration={X}:offset={off:.2f}[v{i}]")
        prev = f"v{i}"
    total = sum(d for _, d in clips) - X * (len(clips) - 1)
    wav = tmp / "m.wav"
    import musica_marca; musica_marca.generar(wav, total, it["clave"], "sankys")
    from boton_suscribir import filtro, pngs as btn
    rojo, gris = btn(W, H, "es", tmp, **BTN)
    ib = len(clips) + 1
    filtros.append(filtro(prev, ib, ib + 1, total, True, "vb"))
    out = tmp / "out.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *entradas, "-i", str(wav),
                    "-loop", "1", "-framerate", str(FPS), "-i", str(rojo), "-loop", "1", "-framerate", str(FPS), "-i", str(gris),
                    "-filter_complex", ";".join(filtros), "-map", "[vb]", "-map", f"{len(clips)}:a",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", "-movflags", "+faststart", *musica_marca.metadatos("sankys"), str(out)], check=True)
    out.rename(ruta)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    return ruta


if __name__ == "__main__":
    import sys
    f = DIR / "cola.json"
    cola = json.loads(f.read_text()) if f.exists() else []
    if "--plan" in sys.argv:
        print("Agregados:", planificar(cola))
        f.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n")
    if "--render" in sys.argv:
        clave = sys.argv[sys.argv.index("--render") + 1]
        print(asegurar_video(next(x for x in cola if x["clave"] == clave)))
