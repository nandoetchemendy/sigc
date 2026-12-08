# Bitácora del equipo

## Integrantes y acuerdos

Indiquen integrantes, responsabilidades iniciales y cómo revisarán el trabajo entre pares.

## Registro de trabajo

Repitan una entrada por sesión relevante.

- Fecha y participantes:
- Propósito de la sesión:
- Cambios realizados y evidencia asociada:
- Decisiones y motivos:
- Dificultades y cómo se investigaron:
- Uso de IA o ayuda externa y cómo se verificó:
- Material generado que se corrigió o descartó y motivo:
- Próximos pasos y responsables:



## ---------- 7/12 -----------------

- Fecha y participantes: 7/12 - Santiago Roldán
- Propósito de la sesión: Realizar el código Python de la tarea 1
- Cambios realizados y evidencia asociada: Se crearon los archivos processor.py y consultas.py
- Decisiones y motivos: Se decidió centralizar la lógica de la aplicación en processor.py, agregando una clase consultas.py para la organización del codigo de errores.
- Dificultades y cómo se investigaron: Ante el flujo del proyecto no hubo grandes dificultades, antes las dificultades relacionadas a codigo especifico sobre lecturas de lineas o tomar datos de los archivos.
- Uso de IA o ayuda externa y cómo se verificó: La inteligencia artificial fue utilizada para corregir código generado en los metodos. La metodología de trabajo fue realizar inicialmente los metodos sin utilización de IA y luego utilizar la IA para corregir y simplificar las funciones permitiendo un mayor entendimiento sobre los mismos.
- Material generado que se corrigió o descartó y motivo: Se probó el flujo de trabajo de processor.py:
Cantidad de consultas: 12
[ERROR] consulta_001: El Webhook devolvió HTTP 404
[ERROR] consulta_002: El Webhook devolvió HTTP 404
[ERROR] consulta_003: El Webhook devolvió HTTP 404
[ERROR] consulta_004: El Webhook devolvió HTTP 404
[ERROR] consulta_005: El Webhook devolvió HTTP 404
[ERROR] consulta_006: El Webhook devolvió HTTP 404
[ERROR] consulta_007: El Webhook devolvió HTTP 404
[ERROR] consulta_008: El Webhook devolvió HTTP 404
[ERROR] consulta_009: El Webhook devolvió HTTP 404
[ERROR] consulta_010: El Webhook devolvió HTTP 404
[ERROR] consulta_011: El Webhook devolvió HTTP 404
[ERROR] consulta_012: El Webhook devolvió HTTP 404

Es el resultado esperado, devolviendo correctamente la cantidad de consultas y enviando errores ante la falta de configuración del Workflow de N8N.

- Próximos pasos y responsables: Generar el Workflow de N8N y configurarlo a traves de consultas.py