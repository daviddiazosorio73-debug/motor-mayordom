---
name: control-calidad
description: "Control y calidad de todos los canales del Fundador (motor 12, LL GO ++): revisa que cada canal haya producido y publicado lo previsto, audita citas, cifras y reglas (contenido reutilizado, IA declarada, salud sin promesas de cura, cripto sin recomendaciones), mide resultados con YouTube Analytics (vistas con interacción, % visto, retención relativa, compartidos, suscriptores) y avance a la monetización, y avisa al Fundador. Úsala para «¿salió todo?», «¿qué funciona?», auditorías, reportes de métricas o antes de un push importante."
---

# Control y calidad

> Versión 1.0 · 2026-12-14 · Creada por orden del Fundador: desde LL GO ++ se revisa la producción de todos los canales.

## 1. Producción (diaria, sin Claude cuando sea posible)
- Leer el `reporte.md` público de cada motor y su `diagnostico` (no se comparten llaves entre motores).
- Por canal: lo programado vs. lo publicado de verdad en YouTube (público a su hora). Falta algo → aviso inmediato al Fundador con causa y arreglo.
- Nunca dar por buena una explicación sin verificarla en YouTube (lección del 14-dic-2026: lo que el Fundador ve manda; se verifica con datos).

## 2. Calidad del contenido (antes del push o por muestreo)
- Citas: «Regla única de citas» (director-canales). Biblia literal solo verificada; Elena G. de White con libro y página o resumida; ciencia revisada por pares con autor, año, revista, DOI.
- Cifras redondeadas hacia abajo y de la fuente; nada inventado.
- Reglas de YouTube: contenido propio por canal (sin reutilizar el mismo video en varios canales salvo los espejos temporales autorizados), contenido sintético declarado, salud sin promesas de cura, finanzas y cripto sin recomendaciones.
- Formato: títulos ≤100, `publicar_en` futuro, GEO (`seo.resumen` + `seo.preguntas`), gancho de 2 s.

## 3. Métricas (semanal)
- YouTube Analytics API por video: `engagedViews`, `averageViewPercentage`, `averageViewDuration`, `relativeRetentionPerformance`, `shares`, `subscribersGained`.
- Ranking de ganchos, temas y formatos que funcionan y que no, por canal → `investigacion/<canal>.md` para que las skills de cada canal lo usen.
- Avance a la monetización por canal (cifras vigentes confirmadas con vigia-tecnologico).

## 4. Aviso al Fundador
PushNotification, 5 líneas: qué faltó, qué funcionó, qué propones. Silencio si todo salió y no hay nada nuevo.
