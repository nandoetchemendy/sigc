# Bitácora del equipo

## 1. Integrantes y acuerdos

**Integrantes:** Mariana Calimaris, Santiago Roldán y Fernando Etchemendy.

- Trabajo colaborativo, con responsabilidades compartidas y repartidas según la experiencia y la disponibilidad de cada integrante.
- GitHub Flow: una rama por tarea y Pull Requests revisados antes de integrar a `main`.
- WhatsApp para la coordinación diaria y Discord para las reuniones de trabajo.
- Los tres integrantes deben poder explicar la solución completa.

## 2. Registro de sesiones

### 04/12 y 06/12 — Análisis y documentación inicial (Fernando Etchemendy)

- **Trabajo:** análisis funcional, requisitos y estructura documental. El 06/12 se simplificó, centrándola en el README y los tres registros obligatorios.
- **IA:** ChatGPT, a partir de la consigna y el starter. Lo generado se trató como propuesta sujeta a revisión del equipo.

### 07/12 — Primer procesador Python (Santiago Roldán)

- **Trabajo:** se crearon `processor.py` y `consultas.py`. La primera ejecución dio HTTP 404 en las 12 consultas, lo esperado porque el workflow todavía no existía. Sirvió para comprobar que los errores se registran.
- **Decisión:** separar la validación del contrato en `consultas.py`.
- **IA:** los métodos se escribieron primero sin IA; después se usó para corregirlos y simplificarlos. Se verificó ejecutando el procesador.

### 08/12 — Validación de consultas (Santiago Roldán)

- **Trabajo:** se definió el JSON enviado al Webhook (`{"id", "question"}`) y se probó validar con regex que la consulta fuera una pregunta.
- **Decisión:** se **descartó** la regex, porque rechazaba consultas válidas sin "¿?" (por ejemplo, "Quiero saber…"). Solo se controla que la consulta no esté vacía.

### 08/12 — Workflow de n8n e integración con Gemini (Fernando Etchemendy)

- **Trabajo:** workflow de 7 nodos (Webhook → leer y extraer la base → preparar contexto → Gemini → Code JS → Respond to Webhook), credencial de Gemini fuera del repositorio y prueba individual con PowerShell. La respuesta fue válida (1978 tokens, `STOP`).
- **Dificultades resueltas:** HTTP 404 del webhook de prueba, falta del nodo de respuesta, caracteres mal mostrados (el archivo estaba bien en UTF-8), demanda alta de Gemini (se resolvió reintentando) y el identificador `institución` con tilde, corregido a `institucion`.
- **Decisiones:** validación completa y persistencia en Python; JavaScript en el nodo Code; distribución del workflow como `workflow.json`.
- **IA:** ChatGPT para la configuración, el prompt, el diagnóstico y el código JavaScript. Se verificó con la respuesta real de Gemini.

### 09/12 — Integración y primeras pruebas (Santiago Roldán)

- **Trabajo:** primera ejecución completa (E1): 9 resolved, 3 needs_review y 1 error por la consulta vacía, con 1,70 s promedio por consulta. Se agregaron 10 casos propios (E2) y apareció un HTTP 500 en 001, que se recuperó al volver a ejecutar.
- **Problemas detectados:** consulta_011 se resolvía cuando debía derivarse; confusión de categorías `horarios`/`calendario`.
- **Decisión:** mantener el envío secuencial (DD-05).
- **IA:** para las métricas, los casos adicionales y la investigación sobre concurrencia. Se verificó con ejecuciones reales.

### 10/12 y 13/12 — Módulos extra (Santiago Roldán)

- **Trabajo:**
  - `estres.py`: 50 consultas en `inbox-pro/`, envío secuencial o con hilos (`ThreadPoolExecutor`), medición de tiempos y reintento controlado.
  - `chatbot.py`: consultas por consola.
  - `menu.py`: menú que agrupa el flujo oficial, el estrés y el chatbot.
  - Cada módulo usa su propio archivo de estado.
- **Resultado:** con hilos, 36 de 48 consultas dieron HTTP 500 por el límite de Gemini. Esto confirmó DD-05.

### 14/12 — Simplificación del procesador y pruebas técnicas (Santiago Roldán)

- **Trabajo:** `processor.py` quedó con 8 funciones y un intento por consulta y por ejecución. Los tiempos (el antiguo `mostrarTiempos`), el resumen y el reintento pasaron a `estres.py`. Se agregaron 17 pruebas automáticas (`tests/pruebas_locales.py`, 17/17 OK) y se reejecutaron las 12 consultas (E3).
- **Decisión:** el reintento controlado funciona y es útil, pero se dejó fuera del flujo oficial por simplicidad. Queda como mejora recomendada.
- **IA:** Claude Code para las pruebas automáticas y la redacción de la documentación. Las pruebas se ejecutaron y los resultados se contrastaron con el código y los archivos de estado.

### 14/12 — Ajuste del prompt para consulta_011 (Mariana Calimaris)

- **Problema:** consulta_011 ("¿Habrá cursos presenciales durante enero de 2027?") se resolvía repitiendo que no hay fechas anunciadas, cuando correspondía derivarla (RN-04).
- **Trabajo:** se agregó al prompt del workflow de n8n la regla *"Si la consulta pregunta por la existencia futura de algo y la documentación solo indica que no hay información publicada, utilizá needs_review"*.
- **Resultado:** consulta_011 pasó a `needs_review` (E4). Se conserva la modificación (ver `docs/pruebas.md`, sección 5).

### 14/12 — Presentación, videos y revisión de la entrega (Fernando Etchemendy)

- **Trabajo:** grabación de los videos del flujo oficial y de los extras, y revisión de la entrega contra la consigna y los criterios de evaluación. Se enlazó el documento del proyecto desde `docs/diseno.md`. Se actualizó la presentación, que pasó de 8 a 11 diapositivas: se reformuló la del problema, se agregaron las de decisiones propias, de la regla del prompt para la consulta_011 y de cómo trabajamos (con el cronograma de plan y avance real), y el cierre pasó a mostrar lo que aprendimos.
- **Decisiones:** en la diapositiva de decisiones se dejaron solo las que tomó el equipo, sin las que ya fijaba la consigna. No se atribuyen los HTTP 500 a los hilos, porque su cantidad varía según la disponibilidad de Gemini.
- **Dificultades:** la revisión mostró que el `workflow.json` del repositorio era anterior al ajuste del prompt. Mariana subió el workflow actualizado.
- **IA:** Claude para contrastar el repositorio con la consigna y los criterios, y para editar la presentación. Cada corrección se aprobó una por una, comparando el texto anterior y el nuevo, y se descartaron o corrigieron varias propuestas (por ejemplo, decisiones que no eran del equipo).
- **Próximos pasos:** entrega y defensa el 15/12 (todo el equipo).

## 3. Contribuciones

| Integrante | Contribuciones |
|---|---|
| Mariana Calimaris | Ajuste del prompt del workflow de n8n para que consulta_011 se derive correctamente; evaluación de su efecto. |
| Santiago Roldán | Estructura del repositorio, procesador Python, validación del contrato, persistencia, integración, pruebas funcionales y técnicas, módulos extra. |
| Fernando Etchemendy | Análisis funcional y documentación inicial, workflow de n8n, integración con Gemini, prompt original y exportación del workflow. |

## 4. Uso de IA

| Herramienta | Uso | Verificación |
|---|---|---|
| ChatGPT | Organización inicial, configuración de n8n, prompt, código JavaScript, diagnóstico de errores | Pruebas del workflow con la respuesta real de Gemini |
| Asistente de código | Corrección del procesador, regex (descartada), métricas, consultas adicionales, concurrencia | Ejecución del procesador y comparación con los resultados esperados |
| Claude Code | Pruebas automáticas y redacción de la documentación | 17 pruebas ejecutadas (OK) y contraste con el código |
