# Sistema inteligente de gestión de consultas — starter

Este paquete prepara el entorno de trabajo del Centro Horizonte, una institución ficticia. El equipo construirá el procesador Python y el workflow de n8n que utiliza Gemini para responder consultas con evidencia o derivarlas a revisión humana.

## Por dónde empezar

1. Consulten la consigna oficial y las tareas del proyecto en la plataforma.
2. Consulten los [criterios de evaluación](criterios_evaluacion.md).
3. Comiencen con las tareas de la plataforma y registren las decisiones del equipo. En «Preparar y verificar el entorno», sigan la [guía de inicio](guia_de_inicio.md).
4. Durante el diseño, la implementación y las pruebas, consulten la [especificación técnica](especificacion_tecnica.md).

La plataforma presenta el proyecto y sus tareas. La especificación define el intercambio de datos y los estados; la guía explica cómo preparar y comprobar las herramientas. Este README se actualizará para explicar cómo funciona y cómo se reproduce la solución del equipo.

## Qué incluye el paquete

| Archivo o carpeta | Función |
|---|---|
| `compose.yaml` | Instancia local de n8n con versión fijada y volumen persistente |
| `knowledge/knowledge_base.md` | Documentación sintética del Centro Horizonte |
| `inbox/consulta_*.txt` | Doce consultas públicas de entrada |
| `http_client.py` | Función `call_n8n` para el transporte HTTP |
| `config.example.json` | Configuración local de ejemplo, sin claves |
| `data/.gitkeep` | Carpeta para los archivos de ejecución locales |
| `plantillas/` | Modelos vacíos de diseño, bitácora y pruebas |
| `guia_de_inicio.md` | Preparación, verificaciones del entorno y diagnóstico |
| `especificacion_tecnica.md` | Contrato JSON y política de estados requeridos para implementar y probar |
| `criterios_evaluacion.md` | Rúbrica pública y evidencias evaluadas |

El equipo desarrollará `processor.py` y `workflow.json` siguiendo la consigna de la plataforma y la especificación técnica.

Pueden usar las plantillas de `plantillas/` para crear los documentos de `docs/` al comenzar el primer hito. Si ya escribieron sus documentos, conserven ese trabajo. Las plantillas no son evidencias de trabajo hasta que el equipo las complete.

## Documentación de la solución del equipo

Durante el proyecto, reemplacen esta sección con información concreta:

- Nombre del equipo e integrantes.
- Qué construyeron y cómo recorre el sistema una consulta.
- Cómo configurar e importar el workflow, seleccionar la credencial y ejecutar el procesador desde una copia limpia. Pueden enlazar la guía común para la instalación.
- Cómo reproducir las pruebas y dónde consultar sus evidencias.
- Decisiones, resultados y limitaciones, con enlaces a `docs/diseno.md`, `docs/bitacora.md` y `docs/pruebas.md`.
- Presentación y demostración en `presentacion/README.md`.

Antes de entregar, el README debe describir su solución y contener comandos que hayan comprobado.

## Cómo funciona el procesador (en construcción)

`processor.py` lee las consultas del inbox, las envía a n8n, valida cada respuesta y guarda el resultado en un archivo de estado.

### Archivos involucrados

| Archivo | Rol |
|---|---|
| `processor.py` | Programa principal: lee consultas, las envía y guarda el estado |
| `consultas.py` | Clase `Consulta`: valida que la respuesta de n8n cumpla el contrato |
| `http_client.py` | `call_n8n`: envía la consulta al Webhook (provisto por el curso) |
| `config.json` / `config.example.json` | URL del Webhook, carpeta del inbox y ruta del archivo de estado |
| `data/state.json` | Diccionario de estados indexado por id (se crea al ejecutar) |

### Recorrido de una ejecución

1. **Configuración** — `getConfig()` lee `config.json`; si no existe, usa `config.example.json`.
2. **Carga del estado** — `cargarEstado()` lee `data/state.json`.
   - Si todavía no existe, empieza con un diccionario vacío `{}`.
   - Si está corrupto (JSON inválido o no es un diccionario), el programa muestra el error y termina con código 1 **sin modificar el archivo**.
3. **Lectura del inbox** — `getConsultas()` recorre `inbox/*.txt` y arma `{id: pregunta}`. El id es el nombre del archivo sin extensión (`consulta_001.txt` → `consulta_001`).
   - Si el inbox está vacío, muestra "Inbox vacío" y termina sin enviar solicitudes.
4. **Envío y validación** — `enviarConsultas()`, por cada consulta:
   - si en el estado ya figura como `resolved` o `needs_review`, se saltea (`[SKIP]`);
   - si el archivo está vacío, se registra como `error` **sin enviarlo** a n8n;
   - si no, envía `{"id", "question"}` a n8n con `call_n8n` y valida la respuesta con `Consulta(respuesta, id).validar()`;
   - si la respuesta es válida, se guarda tal cual en `estado[id]`.
5. **Persistencia** — `guardarEstado()` escribe `data/state.json` **después de cada consulta**, para no perder resultados si el programa se interrumpe. Crea la carpeta `data/` si no existe.

### Manejo de errores

Un error es un fallo técnico, no una decisión del modelo. Se registra como `{"id", "status": "error", "reason"}` con un motivo comprensible, y el resto del estado se conserva.

| Situación | Motivo registrado |
|---|---|
| Consulta vacía | "La consulta está vacía, no se envió a n8n" |
| Fallo de conexión, HTTP de error o JSON inválido (`WebhookError`) | El mensaje de `call_n8n`, p. ej. "El Webhook devolvió HTTP 404" |
| Respuesta que no cumple el contrato (`ValueError` de `Consulta`) | "Respuesta inválida de n8n: …" con las reglas incumplidas |

Las consultas en `error` se reintentan en la **siguiente ejecución**, una sola vez por ejecución (no hay ciclo de reintentos).

### Ejemplo de salida

```text
Cantidad de consultas: 4
[SKIP]  consulta_001: ya está resolved
[ERROR] consulta_002: La consulta está vacía, no se envió a n8n
[ERROR] consulta_003: El Webhook devolvió HTTP 404
[OK]    consulta_004: needs_review
```

### Validaciones de la respuesta (`Consulta`)

- Están los seis campos (`id`, `category`, `status`, `answer`, `reason`, `sources`) y ninguno más.
- `id` coincide con el enviado.
- `category`, `status` y cada fuente de `sources` tienen valores permitidos; `sources` no tiene repetidos.
- Coherencia: `resolved` → `answer` con texto, `reason` null y al menos una fuente; `needs_review` → `answer` null y `reason` con texto.

### Ejecutar

```powershell
docker compose up -d --wait     # n8n con el workflow activo
python processor.py
```

### Estado de la implementación

- [x] No reenviar consultas `resolved` o `needs_review` en ejecuciones posteriores.
- [x] Registrar como `error` una respuesta que no pase la validación.
- [x] Archivo de estado corrupto: informar el problema sin sobrescribirlo.
- [x] Consulta vacía: registrarla como `error` sin enviarla.
- [x] Inbox vacío: terminar sin enviar solicitudes.
- [ ] Workflow de n8n publicado en `/webhook/consultas` (hoy responde 404).
- [ ] Ejecución completa con las 12 consultas del inbox y evidencias en `docs/pruebas.md`.






#Tarea 1: Entorno Python (Avances Santiago) 7/12
Se crea el archivo Processor.py, en dicho archivo se encuentran los metodos getConsultas 
