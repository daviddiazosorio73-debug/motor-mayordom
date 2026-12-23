---
name: "mayordom-youtube"
description: "Escribe los guiones del canal YouTube @MayorDom (Mayordomía Bíblica): sermones lun/mié/vie, análisis mar/jue, 3 shorts diarios y podcast; el motor canales-agent produce y publica. También enlaza cada Short con su video largo y pone las pantallas finales en YouTube Studio."
---

# MayorDom YouTube — guiones y publicación vía motor

> Versión 1.4 · 2026-12-23 · Motor propio e independiente `motor-mayordom` (rama master); títulos virales, `largo_relacionado` y `listas_tema`. · Tarea fija de Claude: enlazar cada Short con su largo y poner pantallas finales en Studio. · Índice verificado de los 68 capítulos en `investigacion/cmc_indice.md`; la serie retoma con el capítulo 2 («Nuestro generoso benefactor») la semana del 9 de noviembre. Regla única de citas; segunda revisión antes del push.

Canal: **MayorDom** (@MayorDom, ID `UCxGgMCMbyiCvRo_T-haI_Ug`, Perú). Idioma: español neutro latinoamericano. Todo gratis. La gerencia (calendario y qué se escribe) es de la skill director-canales.

## Fuentes de contenido
- Biblia: la versión de mayor impacto para el tema (RVR1960, NVI, NTV, LBLA, etc.) o combinadas. Cada cita lleva su versión y sigue la Regla única de citas (todas las skills; ver director-canales).
- Elena G. de White, en especial *Consejos sobre mayordomía cristiana* (edición en español: 15 secciones, 68 capítulos; índice verificado en `investigacion/cmc_indice.md`; texto para verificar citas con su página: PDF del Ellen G. White Estate en https://files.recursos-biblicos.com/EGW/Libros%20EGW%20PDF/Consejos%20sobre%20Mayordom%C3%ADa%20Cristiana.pdf, leído en una sesión con acceso web; egwwritings.org no permite lectura automática). Citas según la Regla única de citas (todas las skills; ver director-canales). Capítulo de la semana: tomarlo de `investigacion/cmc_indice.md` (índice verificado); si falta, no inventar el título: avisar al Fundador.
- Material del Fundador en Drive: carpeta `1nSUHFNb5wjCPDuzfHilRuSwZ2M4GiiO1` (Sermonario de la Semana de Mayordomía 2026 «Todo por amor a Él» y libro).
- Material oficial (sermonarios, lecciones): se adapta con redacción original, se acredita en la descripción y no se copia párrafo a párrafo.

## Formatos y calendario (hora de Lima, UTC−5)
| Formato | `tipo` | Cuándo | Duración |
|---|---|---|---|
| Sermón del capítulo de la semana (3 por capítulo) | `sermon` | Lunes, miércoles y viernes 18:00 | 10–24 min |
| Análisis de otros autores (enriquecer, o corregir y desmentir con fuentes) | `analisis` | Martes y jueves 18:00 | 10–20 min |
| Shorts / Reels (3 diarios) | `short` | 07:00 · 13:00 · 20:30 (12:00Z · 18:00Z · 01:30Z del día siguiente) | 90–190 palabras, 9:16 |
| Podcast (audio más portada) | podcast | Según el plan | Libre |
| Eventos (p. ej. Semana de Mayordomía: 1 sermón por noche) | `sermon` | 18:00 | 10–24 min |

Serie principal: un capítulo de *Consejos sobre mayordomía cristiana* por semana (68 semanas). Por capítulo: extracción de conocimiento, análisis, aplicaciones a la vida diaria y reflexiones.

## Estructura del `sermon`
1. Gancho (primeros 15 s), 2. Contexto y pasaje, 3–6. Ideas clave (texto bíblico + explicación + ilustración), 7. Aplicación concreta + compromiso, 8. Preguntas para meditar + oración + invitación a la siguiente publicación. Al menos 3 escenas con `capitulo`. Escribir para el oído: frases de 8 a 20 palabras, segunda persona, referencias escritas como se pronuncian en `texto` y en formato «Lucas 14:33» en `referencia`.

## Estructura del `analisis`
1. Gancho, 2. Qué dice el autor o video analizado (resumen breve, sin reproducirlo), 3. Lo que es correcto y suma, 4. Lo que hay que corregir, con Biblia y EGW verificadas, 5. Conclusión práctica, 6. Pregunta para comentarios. Tono respetuoso: se corrigen ideas, no se ataca a personas.

## Shorts
2 escenas (`gancho` con `capitulo` y `texto_pantalla`; `mensaje` con `referencia`), título con #shorts, carpeta `<AAAA-MM-DD>-es-short<N>-<slug>`.

## Títulos virales, Short → largo y listas (orden del Fundador, 23-dic-2026)
- **Título del largo:** parte de la DUDA o el conflicto del público, no del capítulo. Máx. 70 caracteres, palabra clave en los primeros 40, una sola promesa que el video cumple. Moldes: pregunta incómoda, contraste, versículo malentendido, escena inesperada («El día que…»). Prohibido «| Mayordomía cristiana, capítulo N»: va en la descripción. Dos o más opciones en `seo.titulos_alternativos`.
- **Título del Short:** tensión que se entiende sin contexto y no revela la respuesta; hasta 70 caracteres más #shorts.
- Escribe primero los largos de la semana y saca de ellos los Shorts. Cada Short lleva `"largo_relacionado"`: carpeta del largo del mismo tema o ID de uno ya publicado.
- Cada largo lleva `seo.listas_tema`: de 1 a 3 nombres exactos de `canales/mayordom/listas_tema.json`. El motor lo agrega cuando ya es público.
- Los avisos de título de `validate.py` se corrigen antes del push.

## Producción (motor `motor-mayordom`, rama master, automático; `canales-agent` ya no publica este canal)
1. Claude escribe `canales/mayordom/proyectos/<AAAA-MM-DD>-es-<tipo>-<slug>/guion.json` (esquema de youtube-agent-skill; ejemplo: cualquier proyecto existente del canal). Antes, lista los proyectos: no repitas un día y tipo que ya exista.
2. `python scripts/validate.py <proyecto>`; segunda revisión por un agente distinto (citas, cifras, tono); commit y push a master.
3. El workflow `producir.yml` (cada hora) produce lo que se publica en las próximas 36 h: voz gratis (Piper `vits-piper-es_MX-claude-high`; Chatterbox con la voz del Fundador si `"voz_fundador": true`), imágenes, subtítulos, render (Shorts 1080x1920; insignia 4K), miniatura, SEO, subida y lista automática por tipo.
4. Imágenes propias opcionales en `imagenes/<id>.jpg`. No representar a Jesús ni a profetas como personas identificables.
5. Revisa el resultado en `publicado.json` (URL) y los logs del workflow si algo falló. Nunca borres un `publicado.json`.

## Podcast
- MP3: `ffmpeg -i in -af loudnorm=I=-16:TP=-1.5 -c:a libmp3lame -b:a 128k out.mp3`.
- Video para YouTube: portada 1920×1080 + audio (`-loop 1 -framerate 1 -tune stillimage -r 1`).
- Portada cuadrada de 3000×3000 para Spotify for Creators.

## SEO
- Título de 70 caracteres como máximo, con la palabra clave al inicio (Shorts: 70 más #shorts); ver «Títulos virales».
- Descripción: los primeros 150 caracteres con el valor del video, pasajes bíblicos, citas de EGW, una pregunta para comentar y el aviso «Narración con voz sintética».
- Etiquetas: 10 a 15, con un total de 500 caracteres como máximo. Hashtags: 3 como máximo.
- Contenido sintético declarado (lo hace el motor). Listas automáticas por tipo (`canales.json`).

## Publicación
- **YouTube:** la hace el motor con `REFRESH_TOKEN_MAYORDOM` (secreto de GitHub): sube en privado con `seo.publicar_en` (UTC; Lima = UTC−5) y YouTube lo hace público a esa hora. Sin `publicar_en`, queda privado.
- **Instagram/Facebook:** con `META_PAGE_TOKEN_MAYORDOM` si existe; si no, manual (Meta Business Suite). Instagram vía vidIQ solo con cuenta conectada y aprobación del Fundador.
- Nunca publicar fuera del calendario aprobado (skill director-canales).

## Enlaces en YouTube Studio (tarea fija de Claude, orden del Fundador 23-dic-2026)
Objetivo: que quien ve un Short pase a un largo. Lo hace Claude, no el Fundador.
1. **Qué enlazar:** la lista `canales/mayordom/ENLACES_SHORTS.md` del motor (Short, largo que le toca y enlace directo a Studio; en los «sugerido», comprobar que el tema coincida). Al terminar cada uno, marcar `"estado": "hecho"` en `enlaces_shorts.json`. Primero los de más vistas (más de 300) y luego los nuevos de la semana, cuando su largo ya sea público.
2. **Con qué largo:** el del mismo tema o de la misma semana. Si hay títulos parecidos, confirmar por el ID del video.
3. **Cómo:** la API de YouTube no lo permite; se hace en un navegador con la sesión de MayorDom abierta. Abrir `https://studio.youtube.com/video/<ID>/edit` → columna derecha, recuadro «Vídeo relacionado» (entre «Visibilidad» y «Subtítulos») → buscar el largo → seleccionarlo → Guardar.
4. **Comprobar:** recargar la página; el recuadro debe mostrar el título del largo. Solo entonces cuenta como hecho.
5. **Pantalla final de cada largo:** Editor → Pantallas finales → «Lista de reproducción» con la lista de su tema (`canales/mayordom/listas_tema.json`; IDs en `listas_tema_estado.json`).
6. **Datos gratis:** el workflow `listas-tema.yml` con `aplicar=0` deja en `listas_tema_estado.json` los Shorts públicos por vistas y las subidas atascadas, sin cambiar nada en YouTube.
7. **Sin sesión o sin computadora vinculada:** no pedir contraseñas ni darlo por hecho. Decir cuántos Shorts faltan y pedir solo que vincule la computadora o inicie sesión.
8. No borrar videos ni cambiar su privacidad sin confirmación expresa del Fundador.

## Reglas
- Prohibido inventar citas, cifras o títulos. Lo que no se pueda verificar se marca [SIN VERIFICAR] y no se publica.
- Respuestas al Fundador: cortas, concisas y verificables. Nunca escribir secretos.
- Coordinación de roles: `mayordom-agent-skill` (`/responsabilidad`).