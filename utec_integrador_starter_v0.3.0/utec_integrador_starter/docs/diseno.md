# Diseño de la solución — SIGC

Versión resumida del diseño. El análisis completo (requisitos RF/RN/RNF, especificaciones técnicas, planificación y diagramas) está en el documento del proyecto *SIGC – Documentación del proyecto* (Word).

## 1. Problema y alcance

Centro Horizonte (institución ficticia) recibe consultas sobre cursos, inscripciones, horarios, calendario y certificaciones. El SIGC lee cada consulta desde un archivo de texto y la envía a un workflow de n8n. Ese workflow usa Gemini para clasificarla y para **responderla con respaldo documental** o **derivarla a revisión humana**. Python conserva el resultado de cada consulta entre ejecuciones.

**Incluido:** procesamiento de `inbox/*.txt`, lectura completa de `knowledge/knowledge_base.md`, clasificación, respuesta o derivación, validación del contrato JSON, persistencia en `data/state.json`, gestión de errores técnicos y reintentos en ejecuciones posteriores.

**Fuera de alcance:** interfaz gráfica, envío de correos, atención posterior de las derivaciones, bases de datos, RAG/embeddings y despliegue público. La revisión humana se limita a registrar el estado `needs_review` y su motivo.

## 2. Recorrido de una consulta

```mermaid
flowchart LR
    A[inbox/consulta_XXX.txt] --> B[processor.py]
    B -- "¿finalizada?" --> S[SKIP]
    B -- "vacía" --> E[(error)]
    B -- "POST {id, question}" --> C[Webhook n8n]
    C --> D[Leer y extraer knowledge_base.md]
    D --> F[Preparar contexto]
    F --> G[Gemini]
    G --> H[Code JS: extraer y parsear JSON]
    H --> I[Respond to Webhook]
    I -- JSON --> B
    B -- "Consulta.validar()" --> J{¿cumple el contrato?}
    J -- sí --> K[(state.json: resolved / needs_review)]
    J -- no --> E
```

1. Python lee la configuración y el estado previo. Selecciona las consultas nuevas o en `error`.
2. Si la consulta está vacía, la registra como `error` sin enviarla.
3. Envía `{"id", "question"}` al Webhook con `call_n8n`.
4. n8n lee la base completa, arma el prompt y llama a Gemini. Después extrae el JSON generado y lo devuelve.
5. Python valida el contrato y guarda el resultado, o un `error` con su motivo, después de cada consulta.

## 3. Responsabilidades

| Componente | Responsabilidad |
|---|---|
| **Python** (`processor.py`, `consultas.py`) | Configuración, lectura del inbox, selección de pendientes, envío, validación completa del contrato, persistencia, registro de errores técnicos. |
| **n8n** (`workflow.json`) | Recibir la solicitud, leer y extraer la documentación, armar el contexto, invocar a Gemini, normalizar la salida y responder al Webhook. |
| **Gemini** (`gemini-3.5-flash-lite`) | Interpretar la consulta, elegir la categoría, decidir `resolved`/`needs_review` según la política y redactar `answer` o `reason` con sus fuentes. |
| **Archivos locales** | `knowledge_base.md` (fuente única), `inbox/` (entradas), `data/state.json` (resultados). |

## 4. Política de estados

| Situación | Estado | Quién lo decide |
|---|---|---|
| Todas las partes se responden con información explícita de la base | `resolved` + `answer` + ≥1 fuente | Gemini |
| Consulta ambigua o sin información suficiente | `needs_review` + `reason` | Gemini |
| Varias preguntas y alguna no se puede responder | `needs_review` de la consulta completa (sin respuestas parciales) | Gemini |
| Fuera de alcance o requiere gestión humana | `needs_review` (fuentes pueden ser `[]`) | Gemini |
| Fallo técnico (vacía, conexión, HTTP, JSON inválido, contrato incumplido) | `error` + motivo; se reintenta en la próxima ejecución | Python |

La **negación explícita** de la base permite responder ("no se ofrece certificación internacional"). La **ausencia** de información no permite afirmar que algo no existe.

## 5. Contrato de respuesta

| Campo | Requisito |
|---|---|
| `id` | Igual al recibido |
| `category` | `institucion`, `cursos`, `inscripciones`, `horarios`, `calendario`, `certificaciones` o `fuera_de_alcance` |
| `status` | `resolved` o `needs_review` |
| `answer` | Texto si `resolved`; `null` si `needs_review` |
| `reason` | `null` si `resolved`; texto si `needs_review` |
| `sources` | Lista sin duplicados de `institucion`, `cursos`, `inscripciones`, `calendario`, `certificaciones` |

## 6. Workflow y prompt

Siete nodos: Webhook (`POST /webhook/consultas`, responde con nodo) → Read/Write Files (`/files/knowledge/knowledge_base.md`) → Extract from File (texto UTF-8) → Edit Fields (`id`, `question`, `knowledge_base`) → Google Gemini (temperatura 0,2, 2048 tokens, 1 candidato) → Code en JavaScript (toma `candidates[0]`, exige `finishReason = STOP`, hace `JSON.parse` y verifica los campos) → Respond to Webhook.

El prompt tiene diez secciones: rol, entrada (consulta y documentación delimitadas con etiquetas), uso exclusivo de la documentación, clasificación, política de respuesta, reglas por estado, fuentes, contrato, protección frente a instrucciones no autorizadas y comprobación final. Decisiones principales:

- La consulta y la documentación se tratan como **datos**, no como instrucciones (caso 023 de pruebas).
- Se explicita que `horarios` y `fuera_de_alcance` son categorías, no fuentes.
- Se prohíben las respuestas parciales: si una parte requiere revisión, se deriva todo.
- Gemini no puede devolver `error`, porque ese estado lo reserva Python para fallos técnicos.

## 7. Decisiones de diseño

| ID | Decisión | Alternativa descartada | Motivo |
|---|---|---|---|
| DD-01 | Separar Python / n8n / Gemini | Todo en Python | Lo exige la consigna; cada parte se prueba por separado |
| DD-02 | Estado en un diccionario JSON | Base de datos | Volumen chico; lo pide la consigna |
| DD-03 | Enviar la base completa a Gemini | Fragmentos / RAG | Lo pide la consigna; más simple |
| DD-04 | Ejecución manual | Vigilar la carpeta | Control de las pruebas |
| DD-05 | Envío secuencial en el flujo oficial | Concurrencia | Con hilos se observaron 36 HTTP 500 en 48 consultas (estrés) |
| DD-06 | Validación completa en Python | Confiar en Gemini | El modelo puede romper el contrato |
| DD-07 | No mover ni borrar los `.txt` | Mover procesados | Trazabilidad y repetición de pruebas |
| DD-08 | Un intento por ejecución en el flujo oficial; reintento controlado en `estres.py` | Reintento controlado en el flujo oficial (útil según las pruebas; queda como mejora recomendada) | Simplicidad del procesador oficial. Ver `docs/pruebas.md` §5 |
| DD-09 | Guardar después de cada consulta, con escritura atómica (`.tmp` + `os.replace`) | Guardar al final | No perder resultados ante un corte |
| DD-10 | n8n en Docker Compose | Instalación local | Entorno reproducible |
| DD-11 | Derivación como estado `needs_review` | Bandeja de atención | Fuera de alcance |
| DD-12 | Configuración en `config.json` | Valores en el código | Portabilidad |
| DD-13 | JavaScript en el nodo Code | Python en n8n | Nativo en n8n, sin configuración extra |
| DD-14 | Módulos extra con estado propio (`state_pro.json`, `chatbot.json`) | Compartir `state.json` | No mezclar pruebas con resultados oficiales (RNF-03) |

## 8. Organización del trabajo

Ver `docs/bitacora.md`, secciones 3 (contribuciones) y 4 (decisiones). El trabajo se organizó con GitHub Flow (ramas por tarea y Pull Requests revisados), WhatsApp para la coordinación diaria y Discord para las sesiones de trabajo.
