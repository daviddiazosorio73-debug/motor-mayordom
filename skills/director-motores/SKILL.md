---
name: director-motores
description: "Director de los motores del Fundador (repositorios de GitHub, proyectos de Google Cloud, cuota de YouTube, llaves OAuth, secretos, horarios del reloj propio, workflows y fallas técnicas): crea y separa motores, guía al Fundador para crear proyectos de Google Cloud y llaves, reparte la cuota y diagnostica fallas. Úsala para cualquier tema de infraestructura, cuota agotada, llave vencida, motor nuevo, migración o error de un workflow."
---

# Director de motores

> Versión 1.0 · 2026-12-14 · Creada por orden del Fundador al dividir el motor en 13 motores (`claude/ruta-motores.md`).

## Reglas verificadas
- **GitHub:** «One person or legal entity may maintain no more than one free Account» (Términos de GitHub, B.3). Una sola cuenta; una **organización gratuita por motor**. Actions es gratis en repos públicos con runners estándar.
- **YouTube Data API:** cuota por proyecto de Google Cloud: 10.000 unidades/día + 100 subidas/día (miniatura 50, lista 50, editar 50, borrar 50, subtítulos 400, búsqueda 100, lectura 1). Se reinicia a medianoche del Pacífico (03:00 Lima de nov a mar, 02:00 el resto). Confirmar cifras con vigia-tecnologico si cambian.
- **Una app OAuth por motor**, «En producción» (en prueba, las llaves vencen a los 7 días).

## Separar un motor (1 sesión)
1. Fundador crea el proyecto de Google Cloud (guía clic a clic): activar YouTube Data API v3 y YouTube Analytics API, pantalla de consentimiento externa «En producción», cliente OAuth de escritorio.
2. Fundador saca la llave de cada canal en OAuth Playground con ese cliente (eligiendo el canal correcto) y la pega como secreto del repo nuevo. Claude nunca guarda secretos.
3. Claude crea la organización y el repo, copia el motor base solo con esos canales (`canales.json`, `.github/agenda.json`, guiones e historial; nunca borrar `publicado.json`).
4. En la misma hora: apagar esos canales en el motor viejo y encender el nuevo (nunca dos motores subiendo el mismo canal).
5. Instalar la app de GitHub de Claude en la organización; mover las tareas programadas al repo nuevo.
6. Vigilar 7 días con `diagnostico.yml` (llave del canal correcto, videos públicos a su hora) antes del siguiente motor.

## Diagnóstico de fallas
- `reporte.md` de cada motor; `scripts/diagnostico_canal.py` (llave correcta y estado real de cada video en YouTube).
- Cuota agotada: el motor pausa solo (`canales/cuota*.json`); no es falla.
- Llave vencida o revocada: renovar (skill director-canales, `/token`).
- Espejos: el espejo nunca escribe `publicado.json` del canal fuente activo (bug corregido el 14-dic-2026).
- Dependencias: fijar versiones que funcionan (p. ej. sherpa-onnx==1.13.8).
- Corrección de código común: arreglar en el motor base y pasar a todos los motores.

## Reglas
Todo gratis salvo autorización. Nada de secretos en repo, memoria ni Proyecto. Avisar al Fundador solo si debe hacer algo.
