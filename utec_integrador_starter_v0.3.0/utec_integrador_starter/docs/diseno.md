# Diseño de la solución — SIGC

Resumen del diseño. El análisis completo (requisitos, especificaciones y diagramas) está en el [documento del proyecto](../presentacion/SIGC_Documentacion_Proyecto.docx).

## 1. Problema y alcance

Centro Horizonte (ficticio) recibe consultas sobre cursos, inscripciones, horarios, calendario y certificaciones. El SIGC lee cada consulta de un `.txt` y la envía a un workflow de n8n, donde Gemini, usando solo la documentación institucional, la **responde con respaldo** o la **deriva a revisión humana**. Python guarda el resultado de cada consulta entre ejecuciones.

**No incluye:** interfaz gráfica, envío de correos, atención de las derivaciones, bases de datos ni RAG. La revisión humana se limita a registrar `needs_review` y su motivo.

## 2. Recorrido de una consulta

```mermaid
flowchart LR
    A[inbox/*.txt] --> B[processor.py]
    B -- "POST {id, question}" --> C[n8n: lee knowledge_base.md]
    C --> G[Gemini]
    G --> C
    C -- JSON --> B
    B -- "Consulta.validar()" --> K[(data/state.json)]
```

1. Python carga el estado previo y selecciona las consultas nuevas o con error. Las vacías quedan en `error` sin enviarse.
2. Las demás se envían a n8n, que agrega la base completa al prompt y llama a Gemini.
3. n8n extrae el JSON generado y lo devuelve.
4. Python valida el contrato y guarda el resultado después de cada consulta.

| Componente | Responsabilidad |
|---|---|
| Python | Configuración, lectura del inbox, envío, validación del contrato, persistencia y errores técnicos |
| n8n | Recibir la solicitud, leer la base, invocar a Gemini, normalizar y devolver el JSON |
| Gemini | Clasificar, decidir `resolved` o `needs_review` y redactar `answer` o `reason` con sus fuentes |

## 3. Política de estados

| Situación | Estado |
|---|---|
| Todas las partes se responden con información explícita de la base | `resolved` + `answer` + al menos una fuente |
| Ambigua, sin información suficiente, fuera de alcance o requiere gestión humana | `needs_review` + `reason` |
| Varias preguntas y alguna sin respuesta | `needs_review` de toda la consulta |
| Fallo técnico (vacía, conexión, HTTP, JSON inválido, contrato incumplido) | `error`, que registra Python y se reintenta en la próxima ejecución |

Una **negación explícita** de la base permite responder; la **ausencia** de información no permite afirmar ni negar.

## 4. Contrato de respuesta

`id` igual al recibido · `category` ∈ {institucion, cursos, inscripciones, horarios, calendario, certificaciones, fuera_de_alcance} · `status` ∈ {resolved, needs_review} · `answer` con texto solo si es `resolved` · `reason` con texto solo si es `needs_review` · `sources` ⊆ {institucion, cursos, inscripciones, calendario, certificaciones}, sin duplicados.

## 5. Workflow y prompt

- **Nodos:** Webhook (`POST /webhook/consultas`) → leer y extraer `knowledge_base.md` → preparar contexto → Gemini (temperatura 0,2) → Code en JavaScript (extrae y parsea el JSON) → Respond to Webhook.
- **Prompt:** rol, consulta y documentación delimitadas, uso exclusivo de la base, categorías, política de respuesta, fuentes, contrato y protección frente a instrucciones no autorizadas.
- **Ajuste posterior (Mariana Calimaris):** regla para que una pregunta sobre algo futuro sin información publicada se derive. Corrigió consulta_011 (ver `docs/pruebas.md`, sección 5).

## 6. Decisiones principales

| ID | Decisión | Motivo |
|---|---|---|
| DD-01 | Separar Python, n8n y Gemini | Lo exige la consigna; cada parte se prueba por separado |
| DD-03 | Enviar la base completa a Gemini | Lo pide la consigna; es más simple que RAG |
| DD-05 | Envío secuencial | Con hilos, 36 de 48 consultas dieron HTTP 500 |
| DD-06 | Validación completa en Python | El modelo puede romper el contrato |
| DD-08 | Un intento por ejecución en el flujo oficial | Simplicidad. El reintento controlado de `estres.py` es útil y queda como mejora recomendada |
| DD-09 | Guardar después de cada consulta, con escritura atómica | No perder resultados ante un corte |
| DD-14 | Estados separados para los módulos extra | No mezclar pruebas con los resultados oficiales |

## 7. Organización

Ver `docs/bitacora.md`.
