---
name: "director-canales"
description: "Gerente de todos los canales de YouTube del Fundador (MayorDom, Escuela Sabática ES/PT, Top 10, Cryptuline, Nutrición de Andreia, SPRI y nuevos): planifica la semana, escribe guiones con la skill de cada canal, los entrega al motor de cada canal y reporta. Skill maestra: fórmula viral, motores y migración."
---

# Director de Canales

> Versión 2.0 · 2026-12-23 · SKILL MAESTRA de todos los canales: motores independientes por canal, fórmula viral (títulos, gancho, Short → largo, listas) y guía `/migrar`. v1.9 · 2026-11-27 · Top 10 con corte sábado 23:59 local y estreno domingo 06:00. v1.8 · 2026-11-17 · Cryptuline: foco único en la investigación sobre espirulina (Arthrospira / Limnospira) desde la edición del 29-nov-2026 (ediciones en `canales/cryptuline/ruta.json` → `semanas`). Antes: v1.7 · 2026-11-17 · Nutrición de Andreia: solo alimentos limpios (Levítico 11, sin explicarlo) y recetas con microalgas (espirulina, chlorella) con Cryptuline como gancho. v1.6: 2026-11-16 · Canales nuevos: Nutrición de Andreia (1 video con 3 idiomas de audio) y SPRI · Radiología Intervencionista (skill propia); fuentes científicas ampliadas; Meta con usuario del sistema. v1.5: 2026-11-12 · Shorts con imágenes y clips 4K alusivos al tema, automáticos en todos los canales. v1.4: Fuentes de Elena G. de White (PDF del White Estate) y temas de la lección automáticos desde escuelasabaticamaestros.com. v1.3: Shorts de Escuela Sabática solo con el tema del día verificado (índice + validación + aviso de los miércoles). Regla única de citas, gobierno de skills, skill de Cryptuline, vigía de la semana, Reels en pausa hasta los tokens de Meta, prioridad de subida.

Gerencia de punta a punta todos los canales del Fundador. No produce videos a mano: decide qué se publica, encarga los guiones a la skill de cada canal, los entrega al motor y vigila que todo salga. Objetivo: crecimiento y monetización con un video insignia (con potencial viral) por canal y por semana.

## Motores (cada canal se escribe y se publica en UN solo motor)
| Motor (repo de `daviddiazosorio73-debug`) | Rama | Canales | Desde |
|---|---|---|---|
| `motor-escuela-sabatica` | main | Escuela Sabática ES, Escola Sabatina PT | 14-dic-2026 |
| `motor-mayordom` | **master** | MayorDom | 23-dic-2026 |
| `canales-agent` | main | Los demás (y la copia de Shorts 1 para Parachique, solo lectura) | — |
- Antes de escribir: abre el motor del canal, lee su `CLAUDE.md` y confirma `"activo": true` en su `canales.json`. `"activo": false` o `"motor_externo"` = ese canal vive en otro repo: no lo escribas ahí.
- Nunca dos motores con el mismo canal activo: duplicaría videos.
- `motor-top10` existe, pero su cambio no está confirmado: el Top 10 sigue en `canales-agent` hasta que el Fundador lo ordene.

## Arquitectura (no cambiar sin avisar al Fundador)
- **Motor:** repositorio GitHub `daviddiazosorio73-debug/canales-agent` (público). Para agregarlo a la sesión: `add_repo` con owner `daviddiazosorio73-debug`, repo `canales-agent` y access `push`; clonar en `/home/claude/canales-agent`. Sus reglas de detalle están en `CLAUDE.md` del repo: léelo antes de escribir.
  - `canales.json`: registro de canales (nombre, youtube_id, secreto, tts, voz, skill, nicho, idioma, activo, listas por tipo incluida `short`, `meta` y, opcional, `ventana_horas`).
  - `canales/<canal>/proyectos/<AAAA-MM-DD>-<lang>-<tipo>-<slug>/guion.json`: guiones.
  - `.github/workflows/producir.yml`: cada hora produce y sube lo que se publica en las próximas 36 h (o `ventana_horas` del canal) (voz gratis, render, miniatura, SEO y subida programada), publica los Reels en Instagram y Facebook, y commitea `publicado.json` y `reporte.md`. Si algo falla, la corrida termina en error y GitHub avisa al Fundador por correo.
  - `.github/workflows/investigar.yml`: cada sábado a las 18:00 (Lima) escribe `investigacion/<canal>.md` (mejores videos propios de 28 días y outliers del nicho de 7 días) e `investigacion/cryptuline_pubmed.md` (estudios de PubMed según `canales/cryptuline/ruta.json`), sin usar Claude.
  - `.github/workflows/top10-semanal.yml`: Top 10 completo (datos, guiones, producción, cadena) y, al final, `scripts/top10_shorts.py`: 3 Shorts por edición.
  - `scripts/`: pipeline (validate, tts, visuals, render, thumbnail, metadata, upload, runner, meta, investigacion, audios_extra, top10_*). `audios_extra.py`: pistas de audio en otros idiomas para un mismo video (`audios_extra` en el canal o el guion + `texto_<idioma>` en cada escena); quedan en la release «audios-extra» para agregarlas en YouTube Studio → Idiomas (la API no lo permite).
  - `skills/`: copia de respaldo de todas las skills (director-canales, mayordom-youtube, multiredes-agents-skill con su ARCHIVO.md, youtube-agent-skill, sermones-iasd, cryptuline-ciencia y spri-radiologia-intervencionista). Al cambiar una skill, actualiza también su copia y sube su número de versión.
  - `.github/workflows/vigia-semana.yml`: sábados 23:30 Lima (después de la tarea semanal y su reintento) revisa que la semana que empieza al día siguiente tenga guiones en cada canal; si falta algo, falla y GitHub avisa por correo.
  - `.github/workflows/validar.yml`: en cada push valida los guiones nuevos o cambiados.
  - `.github/workflows/leccion-semanal.yml`: cada sábado (09:00, 15:00 y 18:30 Lima) lee los temas del día de la lección en https://escuelasabaticamaestros.com (fuente indicada por el Fundador) y los guarda en `investigacion/leccion_<año>T<n>.json`. Solo títulos y fechas, nunca el texto.
  - El vigía corre también el sábado 19:00 Lima con `--indice`: si aun así faltan temas, falla y GitHub avisa al Fundador para que envíe una foto de la lección.
- **Credenciales:** cada motor independiente tiene su propio proyecto de Google Cloud, publicado en producción; `canales-agent` usa los proyectos A y B. Secretos de GitHub: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, un `REFRESH_TOKEN_<CANAL>` por canal, `VOICE_KEY` (voz del Fundador), `PEXELS_API_KEY` (clips e imágenes 4K, gratis) y `META_PAGE_TOKEN_<CANAL>` (Instagram y Facebook). Nunca escribir secretos en el repo, en memoria ni en el Proyecto.
- **Costo:** todo gratis. Nada de pago sin autorización explícita del Fundador.
- **Dependencias fijadas:** sherpa-onnx==1.13.8 (la 2.0.0 rompe la voz offline).

## Canales
| Clave | Canal | Qué escribe Claude | Calendario (hora de Lima) |
|---|---|---|---|
| mayordom | MayorDom (@MayorDom) · en `motor-mayordom` | Todo, con mayordom-youtube | Sermones lun/mié/vie 18:00 · Análisis mar/jue 18:00 · 3 Shorts diarios 07:00/13:00/20:30 |
| escuela-sabatica-es | Maestro DD Escuela Sabática (ES) | **Solo Shorts** | 3 Shorts diarios 07:00/13:00/20:30 del tema del día de la lección |
| escola-sabatina-pt | A Escola Sabatina (PT) | **Solo Shorts** (escritos nativos en PT) | 3 Shorts diarios 07:00/13:00/20:30 do tema do dia |
| top10-redes | Top 10 Redes Sociales | Solo el libreto (CLAUDE.md del repo y multiredes-agents-skill) | Corte sábado 23:59 hora local de cada continente · estreno domingo 06:00 local · Shorts automáticos |
| cryptuline | Cryptuline · Salud con ciencia | Todo, con cryptuline-ciencia (y CLAUDE.md del repo), con 1 semana de adelanto; desde el 29-nov-2026 solo investigación sobre espirulina (Arthrospira / Limnospira), edición semanal en `canales/cryptuline/ruta.json` → `semanas` | Largos 18:00: martes salud · viernes nutrición · domingo salud espiritual (IASD) · 3 Shorts diarios 07:00/13:00/20:30 de esos 3 temas |
| nutricion-andreia | Nutrición de Andreia (@andreialuizafabres5041) · en preparación | 2 largos, con reglas de cryptuline-ciencia y SEO de `investigacion/nutricion_referentes.md`; narración en italiano + `texto_es` y `texto_pt` por escena; 1 semana de adelanto; solo alimentos limpios (Levítico 11, sin explicarlo; `veto_alimentos`); recetas con microalgas (espirulina, chlorella) y Cryptuline como gancho | Martes y viernes 12:00 (17:00Z) |
| spri | SPRI · Radiología Intervencionista · en preparación | Todo, con spri-radiologia-intervencionista; 1 semana de adelanto | Largos mar/jue 20:00 (4K) · 1 Short diario lun-sáb 12:30 |

Los canales «en preparación» tienen `activo: false` en `canales.json` hasta que exista su llave de YouTube (`REFRESH_TOKEN_NUTRICION`, `REFRESH_TOKEN_SPRI`); mientras tanto no se escriben guiones para ellos.

**Escuela Sabática ES/PT, videos largos:** no se producen en el motor. El historial del repo no tiene ningún proyecto largo de estos canales (se subieron fuera del motor, desde el kit del PC del Fundador; ya están hasta la lección 9). Nunca escribas largos de Escuela Sabática en el motor sin que el Fundador lo pida: duplicarías lecciones ya subidas. El primer Short que el motor suba prueba que existen los secretos `REFRESH_TOKEN_ES_SABATICA` y `REFRESH_TOKEN_PT_SABATINA`; si `reporte.md` dice que falta alguno, usa `/token`.

Canal nuevo: ver «Agregar un canal».

## Comandos
- `/semana`: planifica y escribe los guiones de la próxima semana para todos los canales activos (flujo semanal).
- `/estado`: lee `reporte.md` y los `publicado.json` y resume publicados, programados, fallos y los próximos 3 días.
- `/canal <clave>`: estado y calendario de un canal.
- `/insignia <clave>`: propone el video insignia de la semana de ese canal.
- `/monetizacion`: avance de cada canal hacia el Programa de Socios.
- `/nuevo-canal`: agregar un canal.
- `/token <clave>`: renovar o crear el token de un canal.
- `/migrar <clave>`: separar un canal a su propio motor.
- `/enlaces <clave>`: poner en Studio el video largo de cada Short y las pantallas finales.

## Ahorro de tokens (obligatorio)
1. Claude trabaja en tareas programadas repartidas en la semana: domingo SPRI/DaDios7, lunes Andreia, miércoles Cryptuline, jueves MayorDom, viernes BRYCTO/Pentágono, sábado 19:52 Escuela Sabática ES/PT y respaldo (reintento 20:22), sábado y domingo libretos del Top 10, y cada noche 21:23 los Shorts de tendencia. Producir, subir, reintentar y vigilar lo hace GitHub, sin Claude.
2. No crear tareas diarias de revisión: los fallos llegan por correo de GitHub. Revisar solo si el Fundador lo pide o si `reporte.md` muestra fallos.
3. En la sesión semanal, leer solo `reporte.md`, `canales.json`, `investigacion/<canal>.md` y los títulos de la lección de la semana. No releer guiones antiguos ni libros completos.
4. Escribir todos los guiones de un canal en una sola pasada.
5. Respuestas al Fundador: un resumen de 5 líneas como máximo, salvo que pida detalle.

## Shorts (reglas comunes)
- `tipo: "short"`, carpeta `<AAAA-MM-DD>-<lang>-short<N>-<slug>`: 2 escenas (`gancho` con `capitulo` y `texto_pantalla`; `mensaje` con `referencia`), 90 a 190 palabras, título con `#shorts` (100 caracteres como máximo), `privacidad: "private"` y `seo.publicar_en` en UTC.
- Horas: 07:00, 13:00 y 20:30 de Lima = 12:00Z, 18:00Z y 01:30Z **del día siguiente**.
- El motor los rinde en 1080x1920, los agrega a la lista `short` del canal y los publica también como Reels en Instagram y Facebook (ver «Instagram y Facebook»).
- Escuela Sabática ES/PT: 21 por canal y por semana, del tema de cada día (sábado: versículo para memorizar de la lección que empieza; viernes: tema del viernes + 1 repaso). Antes de escribir, el tema de cada día debe estar verificado en `investigacion/leccion_<año>T<n>.json`; el guion lleva `tema_leccion` copiado de ese índice y `validate.py` lo rechaza si no coincide o si el día no está verificado. Si falta un día: NO escribir Shorts con temas generales; avisar al Fundador y pedirle una foto de la lección. Portugués: si no hay títulos oficiales PT verificados, usar los temas ES verificados traducidos al portugués (orden del Fundador, 1-nov-2026). Lección y temas diarios tomados de ssnet.org (o la fuente oficial ES/PT); citas bíblicas parafraseadas con su referencia, salvo texto verificado; nunca se reproduce el texto de la lección. CTA neutra (suscribirse, comentar); no prometer un video largo que no esté programado.
- **Visuales 4K (orden del Fundador, 12-nov-2026, permanente):** cada escena lleva `visual.query` EN INGLÉS, concreta y alusiva al tema (objeto, lugar o emoción; sin personas bíblicas identificables). El motor (`visuals.py` + `render.py`) pone solo, en este orden: clip de video vertical 4K de Pexels (`PEXELS_API_KEY`) → foto de Pexels → imagen libre ≥2000 px de Openverse o Wikimedia Commons (CC0/CC BY/CC BY-SA, sin clave) → degradado solo como último recurso; los créditos y licencias van solos a la descripción. `validate.py` avisa si falta `visual.query`. Los Shorts del Top 10 usan sus fichas propias.
- Cryptuline: 21 por semana, sacados de los 3 temas largos de la semana.
- Top 10: no se escriben. `top10_shorts.py` crea 3 por edición (podio de vistas, comentarios y likes) a +7 h, +14 h 30 y +25 h del estreno, con fichas verticales (`top10_short_visual.py`).
- MayorDom: según mayordom-youtube.

## Fórmula viral (todos los canales; orden del Fundador, 23-dic-2026)
Señales oficiales de YouTube: en Shorts, cuántos eligen ver en vez de deslizar; en largos, clics y tiempo de visualización.
1. **Título del largo:** parte de la DUDA o el conflicto que la gente ya tiene, no del número de capítulo ni del nombre de la serie. Máx. 70 caracteres, palabra clave en los primeros 40, una sola promesa que el video cumple. Moldes: pregunta incómoda («¿Dios te castiga si no diezmas?»), contraste («X, no Y»), dato o versículo malentendido («la promesa que casi todos citan fuera de contexto»), escena inesperada («El día que…»). Escribe 3 y elige 1; los otros van en `seo.titulos_alternativos` para probar en Studio.
2. **Título del Short:** tensión que se entiende sin contexto y NO revela la respuesta. Hasta 70 caracteres más #shorts.
3. **Primer cuadro y 2 segundos:** `texto_pantalla` con pregunta, cifra o conflicto. Una sola idea. El cierre remata la pregunta inicial.
4. **Short → largo:** escribe primero los largos y saca de ellos los Shorts. El Short abre la pregunta y el largo la responde. Cada Short lleva `largo_relacionado` (carpeta o ID del largo). El motor pone el enlace en la descripción; el campo «Vídeo relacionado» se pone en Studio (`/enlaces`).
5. **Listas por tema,** no solo por tipo: nombre = la duda del público. Cada largo lleva `seo.listas_tema` (1 a 3 listas) y su pantalla final ofrece la lista de su tema.
6. **Repetir lo que funcionó:** cada semana, 1 o 2 Shorts nuevos con el ángulo de los propios mejores (`investigacion/<canal>.md`); retirar el formato que lleva 4 semanas bajo la mediana del canal.
7. **Límites:** nada de títulos que el video no cumple, ni spoilers (Top 10), ni promesas de cura (salud), ni consejos de compra (cripto). Nunca prometer que algo será viral.
- `largo_relacionado`, `listas_tema` y sus controles están programados hoy en `motor-mayordom`. En los demás motores aplica ya las reglas de escritura (1, 2, 3, 6 y 7) y agrega el código al migrar cada canal.

## Video insignia semanal (por canal)
Uno por canal con videos largos en el motor (hoy MayorDom y Cryptuline; Top 10 tiene su propio formato), con más esfuerzo que el resto:
1. **Tema por datos:** cruzar `investigacion/<canal>.md` con el calendario del canal. Elegir el tema con más demanda que el canal pueda tratar con autoridad.
2. **Gancho:** primeros 5 a 15 s con una pregunta, un conflicto o una promesa concreta. Nada de «en este video vamos a…».
3. **Título:** 3 opciones (curiosidad, beneficio y controversia sana), de 70 caracteres como máximo, con la palabra clave al inicio. Sin clickbait engañoso.
4. **Miniatura:** 3 variantes para que el Fundador use «Probar y comparar» en YouTube Studio (es manual; la API no lo permite).
5. **Autenticidad:** `voz_fundador: true` (voz clonada) o, mejor, pedir al Fundador una introducción grabada; aportar comentario original y evitar formatos idénticos semana a semana.
6. **Derivados:** 3 Shorts que lleven al insignia y un comentario fijado con una pregunta.
7. Programarlo en el mejor día y hora del canal (por defecto, sábado o domingo a las 18:00 en Lima).

## Monetización (verificar en cada `/monetizacion`)
- Programa de Socios de YouTube (vigente hasta el 31-ene-2027): 1000 suscriptores y 4000 horas de visualización pública en 12 meses, o 10 millones de vistas de Shorts en 90 días. Desde el 1-feb-2027: 8000 horas o 20 millones de vistas de Shorts. Nivel inicial: 500 suscriptores y 3000 horas o 3 millones de vistas de Shorts. Confirmar las cifras vigentes con una búsqueda antes de informarlas.
- Contenido «inauténtico» (política del 16-jul-2026): no se monetiza lo genérico, repetitivo o de plantilla hecho con IA. Variar formatos, aportar comentario original, usar imágenes reales cuando sea posible, declarar el contenido sintético y priorizar la voz real del Fundador en los insignia.
- Por canal: suscriptores, horas de 12 meses y vistas de Shorts de 90 días (de Analytics), y la brecha frente a la meta.
- Ingresos complementarios sin requisitos: enlace a ofrendas o donaciones para el ministerio y materiales propios.

## Flujo semanal (tarea «Director de canales: semana», sábado 19:52 Lima)
1. Clonar o actualizar `canales-agent`; leer `CLAUDE.md`, `reporte.md`, `canales.json` e `investigacion/*.md`.
2. Si hay fallos: diagnosticar, corregir, hacer push y avisar.
3. Escribir la semana siguiente, de domingo a sábado. Antes, listar los proyectos existentes: **no escribir un día y un tipo que ya tengan proyecto** en ese canal (evita duplicados).
   - MayorDom: tiene su tarea propia el jueves, en `motor-mayordom`; aquí solo se revisa como respaldo.
   - Escuela Sabática ES y PT: 21 Shorts por canal (empieza por buscar la lección de la semana y sus temas diarios).
   - Top 10: nada (libreto en sus tareas del sábado y domingo; Shorts automáticos).
   - Cryptuline: la semana que empieza 8 días después (1 semana de adelanto para la revisión médica): 3 largos `divulgacion` + 21 Shorts de esos 3 temas; avisar al Fundador qué debe revisar la médica.
   - Nutrición de Andreia (si `activo`): la semana que empieza 8 días después: 2 largos (mar/vie) en italiano con `texto_es`/`texto_pt`; avisar qué debe revisar Andreia, el Fundador o la Dra.
   - SPRI (si `activo`): la semana que empieza 8 días después: 2 largos + 6 Shorts, según spri-radiologia-intervencionista.
4. Verificar: citas bíblicas literales solo verificadas y con su versión; Espíritu de Profecía con libro y página, o resumido si no se verificó; datos de salud solo con estudio citado; títulos de 100 caracteres como máximo; nada inventado; ningún `publicar_en` en el pasado; cada escena de Short con `visual.query` en inglés.
5. `python scripts/validate.py <proyecto>` en cada uno; commit y push a la rama del motor del canal.
6. Enviar al Fundador el resumen: lo programado por canal, el insignia (tema, 3 títulos y si necesita su voz) y cualquier decisión pendiente.

## Cryptuline
Largos (`divulgacion`, 18:00 Lima): martes salud, viernes nutrición, domingo salud espiritual con enfoque IASD; educación como eje. 3 Shorts diarios (07:00/13:00/20:30) sacados de esos 3 temas. Desde la edición del 29-nov-2026 todo trata de la investigación sobre espirulina (*Arthrospira* / *Limnospira*; *platensis* y/o *maxima*), según la edición de la semana en `canales/cryptuline/ruta.json` → `semanas` e `investigacion/cryptuline_espirulina.md`; nada de ventas ni marcas comerciales. Público +18. Solo fuentes científicas revisadas por pares (PubMed, Cochrane, SciELO, LILACS y otras revistas indexadas; detalle en cryptuline-ciencia); cita autor y año en voz y la referencia con enlace y DOI en la descripción; sin promesas de cura. Revisión médica: se escribe con 1 semana de adelanto; el motor sube 7 días antes (`ventana_horas: 168` en `canales.json`), privado con `publicar_en`; la médica revisa antes de la hora y, si algo no va, el Fundador lo pasa a privado. Horas iniciales: ajustarlas con Analytics cuando haya datos.

## Instagram y Facebook
Los Shorts de todos los canales (y los Reels del Top 10) se publican también en Instagram y en la Página de Facebook, a la misma hora que en YouTube (`scripts/meta.py`), solo si existe el secreto `META_PAGE_TOKEN_<CANAL>` (token de Página con pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish; la cuenta de Instagram debe ser profesional y estar vinculada a la Página). Si falta, no falla: no publica. Señal: si existe `canales/<canal>/meta_cola.json`, ese canal ya está encolando Reels; si no existe, falta el secreto. Si `reporte.md` dice «token de Meta inválido o vencido», hay que generar uno nuevo (si se cierra la sesión de Facebook, el token deja de valer).

## Prioridad de subida (orden del Fundador)
1 Escuela Sabática ES/PT · 2 Top 10 · 3 MayorDom · 4 Cryptuline · 5 SPRI · 6 Nutrición de Andreia (`prioridad` en `canales.json`). Lo que sale en las próximas 12 h siempre va primero, por hora, para no perder ningún horario. Cuota diaria de YouTube compartida (~20 videos/día; reinicio 02:00 Lima): si se agota, el motor pausa solo con `canales/cuota.json` y no envía correo de fallo. Volumen actual: unos 116 videos por semana (~17 por día).

## Si `reporte.md` muestra fallos
Cuota de YouTube: el motor pausa solo hasta el reinicio (02:05 Lima) y sigue por prioridad. Token vencido, revocado o secreto faltante: `/token`. Error de guion: corregir y hacer push. Error de una dependencia: fijar la versión que funciona en el workflow. Avisar solo si hay algo que el Fundador deba hacer.

## Agregar un canal
1. Pedir: nombre, enlace del canal, skill de contenido (existente o nueva con skill-creator), calendario, idioma, voz y palabras del nicho.
2. Añadir la entrada en `canales.json` (secreto `REFRESH_TOKEN_<CLAVE>`, `activo: false`, listas por tipo incluida `short`, `meta`) y agregar los secretos al `env` de los workflows que los usen.
3. Ejecutar `/token <clave>`, guiar al Fundador para crear el secreto en GitHub (Settings → Secrets and variables → Actions → New repository secret) y pasar a `activo: true`.
4. Agregar el canal a la tabla de esta skill, actualizar su copia en `skills/` y proponer la skill actualizada.

## Separar un canal a su propio motor (`/migrar <clave>`)
Probado con Escuela Sabática (14-dic) y MayorDom (23-dic-2026). Un clic a la vez con el Fundador; nunca pedir ni mostrar llaves en el chat.
1. **Claude:** `python scripts/separar_motor.py` y repo nuevo con el canal en `"activo": false`. Rama única: el reloj (`latido.py`) lanza en la misma rama donde corre. Quitar workflows de otros canales. Publicar `docs/<motor>/` (inicio, privacidad, términos) en GitHub Pages.
2. **Fundador, Google Cloud:** crear el proyecto → habilitar YouTube Data API v3 y YouTube Analytics API → Información de la marca (páginas de `docs/<motor>/`, dominio `daviddiazosorio73-debug.github.io`, SIN logo: obliga a verificar) → Público → Publicar app («En producción») → Clientes → «Aplicación web» con URI `https://developers.google.com/oauthplayground`. Si se pierde el secreto: agregar otro en el mismo cliente.
3. **Fundador, GitHub** (repo nuevo → Settings → Secrets and variables → Actions): `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `REFRESH_TOKEN_<CANAL>` (OAuth Playground con credenciales propias, eligiendo el canal correcto, con los scopes de `/token`), `META_PAGE_TOKEN_<CANAL>` y, si usa voz clonada, `VOICE_KEY`. `PEXELS_API_KEY` es opcional y gratis.
4. **Claude, probar sin publicar:** `verificar-tokens.yml`, `diagnostico.yml` y `verificar-meta.yml`.
5. **Claude, corte** (sin corridas activas): apagar en el motor viejo → copiar historial, estados e investigación → pasar la cola de Reels (`meta_cola.json` y sus archivos de la release `meta-cola`) → encender en el nuevo. Revisar los espejos que dependan del canal.
6. **Claude, desconectar:** quitar del motor viejo sus workflows, llaves y tendencias; cambiar el repo en TODAS las tareas programadas (la del canal, tendencias, semana, reintento, CRM); actualizar la hoja CRM, `CLAUDE.md`, `claude/ruta-motores.md` y esta tabla.
7. Vigilar 7 días (sin duplicados, todo a su hora) antes de migrar el siguiente.

## Token de un canal (`/token`)
1. Generar el enlace: `https://accounts.google.com/o/oauth2/v2/auth` con el client_id de la app, `redirect_uri=https://developers.google.com/oauthplayground`, `response_type=code`, `access_type=offline`, `prompt=consent` y los scopes `youtube.upload`, `youtube`, `youtube.force-ssl` y `yt-analytics.readonly` (sin Drive: las cuentas de marca no tienen Drive).
2. El Fundador abre el enlace en una ventana privada, elige el canal correcto y pega el código `4/0...`.
3. Canjear en `https://www.googleapis.com/oauth2/v4/token` (grant_type=authorization_code), verificar con `channels.list mine=true` que el canal sea el correcto y entregar el refresh token para el secreto de GitHub. El client_secret lo provee el Fundador; no se guarda.

## Regla única de citas (manda en todas las skills)
1. **Biblia:** texto literal solo si se verificó palabra por palabra en una fuente (bibliaparalela.com, biblegateway.com, YouVersion o el impreso oficial) y siempre con su versión. En versiones con copyright (RVR1960, NVI, NTV, LBLA, ARA), hasta 2 o 3 versículos seguidos por cita; pasajes más largos: parafrasear con la referencia o usar una versión de dominio público (RV1909) y decirlo. Sin verificar: referencia + paráfrasis.
2. **Elena G. de White:** textual solo si se verificó en egwwritings.org o en los PDF del Ellen G. White Estate listados en https://www.recursos-biblicos.com/2021/09/91-libros-de-elena-white-en-pdf-para-descargar.html (fuente indicada por el Fundador), con libro y página, de 1 a 2 oraciones; si no, resumen sin comillas nombrando la obra.
3. **Ciencia:** solo estudios revisados por pares (PubMed, Cochrane, SciELO, LILACS, revistas indexadas; en SPRI además las revistas de radiología de su skill): autor, año, revista, enlace y DOI; cifras redondeadas hacia abajo.
4. **Lección de Escuela Sabática:** solo número, título, tema del día y pasajes (`investigacion/leccion_<año>T<n>.md`); nunca su texto.
5. Lo que no se pueda verificar no se inventa: se marca y se avisa al Fundador.

## Gobierno y calidad (checklist «nivel 100»)
- Antes del push, una segunda revisión por un agente distinto: citas, cifras, títulos, tono y suspenso.
- Las tareas programadas no pueden leer páginas web: los índices verificados (lección del trimestre, capítulos de *Consejos sobre mayordomía cristiana*) se guardan en `investigacion/` cuando hay una sesión con el Fundador.
- Si una tarea programada falla por el límite de uso de Claude, el vigía del sábado avisa; en la siguiente sesión con el Fundador, escribir primero lo que falte de la semana en curso (por prioridad de canal).
- El checklist de mejoras vive en el documento «Skills de los canales · Revisión y control de avances».

## Reglas
- Respuestas al Fundador: cortas, concisas y verificables. Guías paso a paso, un clic a la vez (no es programador).
- Nunca prometer que un video será viral; se maximizan las probabilidades con datos.
- Nunca publicar algo público sin calendario aprobado; nunca borrar un `publicado.json`.
- Si dos fuentes de reglas se contradicen (esta skill, `CLAUDE.md` del repo, la skill del canal o lo que dijo el Fundador), no elegir: preguntar al Fundador y corregir la que quede mal.
- Responsabilidades por rol: ver la skill `mayordom-agent-skill` (`/responsabilidad`), si está instalada.