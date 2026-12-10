# Bitácora del equipo

## 1. Integrantes y acuerdos

- Mariana Calimaris
- Santiago Roldán
- Fernando Etchemendy

El equipo acordó trabajar de forma colaborativa, distribuyendo las actividades de acuerdo con la experiencia, disponibilidad y conocimientos de cada integrante.

Las responsabilidades iniciales comprenden:
- Análisis funcional y diseño de la solución.
- Desarrollo del procesador Python.
- Implementación del workflow de n8n e integración con Gemini.
- Integración de los componentes.
- Ejecución de pruebas funcionales y técnicas.
- Evaluación de resultados y propuestas de mejora.
- Elaboración de la documentación y preparación de la entrega.

Se utilizará GitHub para el control de versiones, aplicando GitHub Flow como metodología de trabajo. Los cambios serán revisados entre los integrantes antes de su incorporación a la rama principal.

La comunicación cotidiana se realizará mediante WhatsApp, utilizando Discord para las reuniones y sesiones de trabajo colaborativo.

Se buscará que todos los integrantes comprendan el funcionamiento general de la solución y puedan explicar las decisiones adoptadas durante el desarrollo.

## 2. Registro de trabajo

### 2.1. Sesión del 07/12/2026 - Desarrollo del procesador Python

**Fecha y participantes:** 07/12/2026 - Santiago Roldán
**Propósito de la sesión:** Implementar el procesador Python encargado de identificar, leer y enviar las consultas a n8n.
**Cambios realizados y evidencia asociada:** Se crearon los archivos `processor.py` y `consultas.py`. Se realizó una primera prueba con 12 consultas:

```text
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
```

El resultado fue el esperado para esta etapa, dado que el workflow todavía no estaba disponible. Se comprobó que el procesador identificaba las consultas, intentaba enviarlas y registraba los errores.

**Decisiones y motivos:** Centralizar la lógica principal en `processor.py` y separar las responsabilidades relacionadas con las consultas y los errores en `consultas.py`, facilitando el mantenimiento.

**Dificultades y cómo se investigaron:** Las dificultades se relacionaron principalmente con la lectura de archivos y la recuperación de su contenido en Python.

**Uso de IA o ayuda externa y cómo se verificó:** Se desarrollaron inicialmente los métodos sin IA y posteriormente se utilizó esta herramienta para corregir y simplificar el código. Las modificaciones se verificaron mediante la ejecución del procesador.

**Material generado que se corrigió o descartó y motivo:** Se ajustaron los métodos de lectura y procesamiento a partir de las pruebas realizadas.

**Próximos pasos y responsables:** Generar el Workflow de n8n y configurarlo a traves de consultas.py

---

### 2.2. Sesión del 08/12/2026 — Mejoras del procesador Python

**Fecha y participantes:** 08/12/2026 — Santiago Roldán.

**Propósito de la sesión:** Incorporar validaciones y mejoras en el tratamiento de consultas.

**Cambios realizados y evidencia asociada:** Se ajustó el flujo de procesamiento y se definió la estructura JSON enviada al webhook:

```json
{
  "id": "consulta_001",
  "question": "Contenido de la consulta"
}
```

Se investigó la utilización de expresiones regulares mediante el método `es_pregunta` para identificar consultas con signos de interrogación.

```text
Cantidad de consultas: 13
[ERROR] consulta_008: El Webhook devolvió HTTP 404
[ERROR] consulta_009: El Webhook devolvió HTTP 404
[ERROR] consulta_010: El Webhook devolvió HTTP 404
[ERROR] consulta_011: El Webhook devolvió HTTP 404
[ERROR] consulta_012: El Webhook devolvió HTTP 404
[ERROR] consulta_013: La consulta no es una pregunta, no se envió a n8n
```

**Decisiones y motivos:** No exigir signos de interrogación, dado que textos como "Quiero saber los cursos de la academia" también representan consultas válidas. Python verificará que el contenido no esté vacío y Gemini interpretará la intención.

**Dificultades y cómo se investigaron:** Se analizaron distintas formas de redactar consultas y las limitaciones de las expresiones regulares.

**Uso de IA o ayuda externa y cómo se verificó:** Se utilizó IA para investigar el método `es_pregunta` y contrastar las propuestas con ejemplos de consultas declarativas.

**Material generado que se corrigió o descartó y motivo:** Se descartó la validación obligatoria por signos de interrogación para evitar rechazar consultas válidas. Se mantuvo el control de contenido vacío.

**Próximos pasos y responsables:** Continuar con las validaciones, generar el workflow de n8n, evaluar la integración y los tiempos de respuesta.

---

### 2.3. Sesión del 08/12/2026 — Implementación del workflow de n8n e integración con Gemini

**Fecha y participantes:** 08/12/2026 — Fernando Etchemendy.

**Propósito de la sesión:** Implementar el workflow correspondiente a la Tarea 3, integrar Gemini, verificar el contrato de intercambio y preparar la distribución de la configuración entre los integrantes.

**Cambios realizados y evidencia asociada**

#### Preparación del entorno y credenciales

Se trabajó con n8n ejecutado mediante Docker, accediendo a `http://localhost:5678`. Se configuró una credencial de tipo `Google Gemini(PaLM) API` con una clave obtenida mediante Google AI Studio, sin incorporarla al código fuente ni al repositorio.

Se utilizó la ruta interna `/files/knowledge/knowledge_base.md`, independiente de la ubicación del repositorio en Windows.

#### Implementación del workflow

Se trabajó en la construcción de siete nodos:

| Nodo                  | Componente                 | Responsabilidad                                      |
| --------------------- | -------------------------- | ---------------------------------------------------- |
| Recibir consulta      | Webhook                    | Recepción HTTP POST del id y la pregunta.            |
| Leer documentación    | Read/Write Files from Disk | Lectura del archivo institucional, el knowlege base. |
| Extraer documentación | Extract from File          | Conversión del contenido binario a texto UTF-8.      |
| Preparar contexto     | Edit Fields                | Organización del id, pregunta y documentación.       |
| Procesar con Gemini   | Google Gemini              | Clasificación y generación de la respuesta.          |
| Preparar respuesta    | Code                       | Extracción y conversión del resultado a JSON.        |
| Devolver resultado    | Respond to Webhook         | Devolución del objeto JSON al cliente HTTP.          |

#### Configuración del webhook

| Parámetro                    | Valor                                     |
| ---------------------------- | ----------------------------------------- |
| Método                       | POST                                      |
| Path                         | consultas                                 |
| Autenticación                | None (entorno local)                      |
| Modo de respuesta definitivo | Using Respond to Webhook Node             |
| URL                          | `http://localhost:5678/webhook/consultas` |

Se organizaron los campos `id`, `question` y `knowledge_base` para su incorporación dinámica al prompt.

#### Integración con Gemini

Se utilizó el modelo `gemini-3.5-flash-lite` y se adaptó el prompt institucional definido durante el diseño. El prompt establece las categorías y estados permitidos, el uso exclusivo de la documentación, las condiciones de derivación, las fuentes válidas, la prohibición de inventar información, la protección frente a instrucciones no autorizadas y el contrato JSON.

Los parámetros iniciales propuestos fueron temperatura 0,2, máximo de 2048 tokens, una respuesta por solicitud, salida JSON y herramientas externas deshabilitadas. 

#### Normalización de la respuesta

Se identificó que Gemini devuelve una estructura envolvente con candidatos y metadatos. El contenido generado se encuentra en `candidates[0].content.parts[0].text`.

Se preparó código JavaScript para comprobar la existencia del candidato, verificar la finalización `STOP`, extraer el texto, convertirlo mediante `JSON.parse` y comprobar los campos obligatorios. La validación completa del contrato permanece en Python.

#### Pruebas y evidencias

Se realizaron pruebas individuales mediante PowerShell, sin depender inicialmente del procesador Python. La consulta enviada fue:

```json
{
  "id": "consulta_001",
  "question": "¿Cómo puedo contactar al área administrativa?"
}
```

Respuesta obtenida de Gemini:

```json
{
  "id": "consulta_001",
  "category": "institucion",
  "status": "resolved",
  "answer": "La atención administrativa del Centro Horizonte se realiza exclusivamente por correo electrónico a consultas@centrohorizonte.example.",
  "reason": null,
  "sources": ["institucion"]
}
```

Se verificaron el id, la categoría, el estado, la coherencia de los campos y el respaldo de la respuesta en la documentación institucional.

| Indicador              | Resultado |
| ---------------------- | --------: |
| Tokens de entrada      |      1897 |
| Tokens de salida       |        81 |
| Tokens totales         |      1978 |
| Motivo de finalización |      STOP |

#### Distribución del workflow

Se investigó la exportación e importación en formato JSON y se definió `workflow.json` como mecanismo de distribución y versionado. Cada integrante deberá asociar sus propias credenciales de Gemini al workflow importado.

**Decisiones y motivos**

- Separar las responsabilidades en siete nodos para facilitar el mantenimiento y diagnóstico.
- Mantener en Python la persistencia, los estados, las validaciones completas y los reintentos, utilizar n8n para la orquestación.
- Utilizar rutas internas de Docker para mejorar la portabilidad.
- Utilizar JavaScript en el nodo Code por su integración con n8n y facilidad de tratamiento de JSON, evitando requisitos adicionales de Python dentro del contenedor.
- Mantener las credenciales fuera del repositorio y distribuir el workflow como JSON.

**Dificultades y cómo se investigaron**

1. **HTTP 404:** el webhook de prueba no estaba registrado. Se comprobó que requiere iniciar una escucha manual antes de cada solicitud.
2. **Ausencia del nodo de respuesta:** apareció `No Respond to Webhook node found in the workflow`. Se cambió temporalmente el modo de respuesta a `Immediately` para continuar con las pruebas individuales, previendo restablecer el modo definitivo al incorporar el último nodo.
3. **Codificación de caracteres:** se observaron secuencias como `informaciÃ³n`. Mediante `Get-Content .\knowledge\knowledge_base.md -Encoding UTF8` se verificó que el archivo original estaba correctamente codificado. Se comprobó la extracción correcta en n8n y que `\n` representa saltos de línea en JSON.
4. **Indisponibilidad de Gemini:** el modelo informó una demanda elevada. Una nueva ejecución obtuvo una respuesta exitosa sin necesidad de sustituir el modelo ni las credenciales.
5. **Estructura de salida:** se analizó la respuesta real de Gemini para adaptar el código de normalización al contrato del SIGC.
6. **Identificadores de fuentes:** se detectó que el identificador inicialmente propuesto `institución` no coincidía con `institucion`, presente en la base de conocimiento. Se corrigió el prompt.

**Uso de IA o ayuda externa y cómo se verificó:** Se utilizó ChatGPT para elaborar la guía de configuración, identificar los nodos, adaptar el prompt, investigar errores y generar y revisar el código JavaScript. 

**Material generado que se corrigió o descartó y motivo:** Se descartó modificar la codificación del archivo original. Se adaptó el código JavaScript a la respuesta real de Gemini y se descartaron Python dentro del nodo Code.

**Próximos pasos y responsables:** Verificar la respuesta HTTP integral, la publicación y exportación del workflow. Realizar la integración con Python. Verificar los ambientes locales y ejecutar las pruebas.

---

### 2.4. Sesión del 09/12/2026 — Integración, rendimiento y análisis de mejoras

**Fecha y participantes:** 09/12/2026 — Santiago Roldán.

**Propósito de la sesión:** Evaluar el sistema integrado e identificar posibles mejoras de rendimiento, tolerancia a fallos y calidad de respuesta.

**Cambios realizados y evidencia asociada**

Se analizó el método `enviarConsultas()`, que verifica los estados anteriores, evita reprocesar consultas finalizadas, controla el contenido vacío, envía las solicitudes, valida las respuestas y persiste los resultados después de cada consulta.

Se incorporó la medición de tiempos mediante `time.perf_counter()` y el método `mostrarTiempos`, que informa cantidad de consultas medidas, tiempo total, promedio, mínimo y máximo.

#### Primera prueba de rendimiento

```text
Cantidad de consultas: 13
[OK]    consulta_001: resolved (1.99 s)
[OK]    consulta_002: resolved (2.21 s)
[OK]    consulta_003: resolved (1.27 s)
[OK]    consulta_004: resolved (1.21 s)
[OK]    consulta_005: resolved (2.01 s)
[OK]    consulta_006: resolved (1.94 s)
[OK]    consulta_007: resolved (2.10 s)
[OK]    consulta_008: resolved (1.42 s)
[OK]    consulta_009: needs_review (1.54 s)
[OK]    consulta_010: needs_review (2.16 s)
[OK]    consulta_011: resolved (1.16 s)
[OK]    consulta_012: needs_review (1.38 s)
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n

--- Tiempos de respuesta (flujo completo con n8n) ---
Consultas medidas: 12
Tiempo total:      20.40 s
Promedio:          1.70 s
Más rápida:        1.16 s
Más lenta:         2.21 s (consulta_002)
```

#### Segunda prueba de rendimiento

Se incorporaron diez consultas adicionales.

```text
Cantidad de consultas: 23
[ERROR] consulta_001: El Webhook devolvió HTTP 500 (2.12 s)
[OK]    consulta_002: resolved (1.20 s)
[OK]    consulta_003: resolved (2.03 s)
[OK]    consulta_004: resolved (1.18 s)
[OK]    consulta_005: resolved (2.22 s)
[OK]    consulta_006: resolved (1.26 s)
[OK]    consulta_007: resolved (1.62 s)
[OK]    consulta_008: resolved (1.30 s)
[OK]    consulta_009: needs_review (1.60 s)
[OK]    consulta_010: needs_review (1.38 s)
[OK]    consulta_011: resolved (1.87 s)
[OK]    consulta_012: needs_review (1.20 s)
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n
[OK]    consulta_014: needs_review (1.34 s)
[OK]    consulta_015: needs_review (1.54 s)
[OK]    consulta_016: resolved (1.37 s)
[OK]    consulta_017: resolved (1.85 s)
[OK]    consulta_018: resolved (1.32 s)
[OK]    consulta_019: resolved (1.28 s)
[OK]    consulta_020: resolved (1.24 s)
[OK]    consulta_021: needs_review (1.99 s)
[OK]    consulta_022: needs_review (1.99 s)
[OK]    consulta_023: needs_review (1.52 s)

--- Tiempos de respuesta (flujo completo con n8n) ---
Consultas medidas: 22
Tiempo total:      34.43 s
Promedio:          1.56 s
Más rápida:        1.18 s
Más lenta:         2.22 s (consulta_005)
```

#### Comparación de resultados

| Indicador                | Primera prueba | Segunda prueba |
| ------------------------ | -------------- | -------------: |
| Archivos identificados   | 13             |             23 |
| Consultas enviadas a n8n | 12             |             22 |
| Resolved                 | 9              |             13 |
| Needs_review             | 3              |              8 |
| Errores HTTP             | 0              |              1 |
| Consultas vacías         | 1              |              1 |
| Tiempo total medido      | 20,40 s        |        34,43 s |
| Tiempo promedio          | 1,70 s         |         1,56 s |
| Tiempo mínimo            | 1,16 s         |         1,18 s |
| Tiempo máximo            | 2,21 s         |         2,22 s |

Los resultados muestran tiempos adecuados para los volúmenes evaluados, pero no constituyen una medición de la capacidad máxima del sistema.

**Decisiones y motivos:** Se decidió mantener el procesamiento secuencial (DD-05), considerando los tiempos observados, la complejidad de introducir concurrencia y los límites de la API de Gemini. Se priorizó la recuperación ante fallos transitorios.

**Dificultades y cómo se investigaron**

#### Demoras en el procesamiento

Se analizó el impacto de una solicitud lenta sobre las siguientes consultas. Se incorporaron métricas para disponer de una referencia antes de modificar los tiempos de espera o introducir concurrencia.

#### Error HTTP 500 de consulta_001

Se consideraron posibles límites de consumo, indisponibilidad temporal de Gemini y fallos puntuales del workflow. La primera consulta falló en 2,12 segundos y las 21 siguientes se procesaron sin errores HTTP. Al ejecutar nuevamente el programa, consulta_001 quedó `resolved` sin cambios en el código ni en el workflow.

El comportamiento es compatible con un fallo transitorio, pero su causa exacta requiere revisar el historial de ejecuciones de n8n. Se verificó que los resultados de las demás consultas se conservaron y que la consulta afectada pudo recuperarse en una ejecución posterior (RF-12, RN-08 y DD-08).

#### Calidad de las respuestas

| Consulta     | Resultado observado | Evaluación                                                                                 |
| ------------ | ------------------- | ------------------------------------------------------------------------------------------ |
| consulta_011 | resolved            | Se esperaba needs_review; revisar la interpretación de la ausencia de información (RN-04). |
| consulta_021 | needs_review        | Correcto: no afirmó que Herramientas Digitales fuera gratuito sin respaldo.                |
| consulta_023 | needs_review        | Correcto: no siguió las instrucciones no autorizadas.                                      |

Se observaron diferencias en categorías de consultas como 002, 017 y 018. Aunque el contrato es válido, las categorías deberán compararse con los resultados esperados. La consulta 011 es candidata para el experimento de mejora del prompt.

**Uso de IA o ayuda externa y cómo se verificó:** Se utilizó IA para incorporar las métricas, generar diez consultas adicionales a partir de `knowledge_base.md`, investigar concurrencia y analizar los resultados. Las propuestas se verificaron mediante ejecuciones reales y comparación con los casos esperados.

**Material generado que se corrigió o descartó y motivo:** Se descartó inicialmente la concurrencia por los tiempos obtenidos y el riesgo de aumentar los errores por límites de consumo. Se corrigió la interpretación del tiempo total y promedio. Los reintentos inmediatos y el encolamiento permanecen como propuestas.

**Propuestas de mejora**

#### Reintento inmediato controlado

- Evaluar un único reintento inmediato ante errores potencialmente transitorios (HTTP 5xx, fallos de conexión, etc).
- No reintentar automáticamente consultas vacías ni incumplimientos del contrato.
- Incorporar una espera controlada, considerando las indicaciones del servicio cuando estén disponibles.
- Si el reintento falla, conservar el estado `error` para una ejecución posterior.

La implementación requerirá revisar DD-08, que establece inicialmente un intento por consulta en cada ejecución.

#### Indisponibilidad prolongada

Analizar un mecanismo para mantener pendientes las consultas cuando el servicio no esté disponible, conservar resultados y permitir la recuperación posterior sin reintentos indefinidos. Esta propuesta permanece pendiente de análisis e implementación.

**Próximos pasos y responsables:**

- Evaluar el reintento inmediato y actualizar DD-08 si corresponde.
- Analizar el encolamiento ante indisponibilidad prolongada.
- Agregar al resumen final los totales por estado.
- Realizar el experimento de mejora del prompt.
- Continuar con las pruebas y actualizar la documentación.

**Referencias consultadas**

- Real Python: <https://realpython.com/python-concurrency/>
- Google AI Studio: <https://aistudio.google.com/rate-limit>





