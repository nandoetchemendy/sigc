# Manual del código — SIGC

Guía para que cualquier integrante del equipo entienda, ejecute y explique el código en la defensa. Primero se explica el **flujo oficial** (`processor.py`), después los archivos que usa y, al final, los **módulos extra** (estrés, chatbot y menú).

## 1. Mapa rápido

| Archivo | ¿Oficial? | Qué hace |
|---|---|---|
| `processor.py` | Sí | Programa principal: lee el inbox, envía a n8n, valida y guarda el estado. |
| `consultas.py` | Sí | Clase `Consulta`: valida que la respuesta de n8n cumpla el contrato JSON. |
| `http_client.py` | Sí (provisto por el curso) | `call_n8n`: hace el POST al Webhook y devuelve un diccionario. |
| `config.json` / `config.example.json` | Sí | URL del Webhook y rutas del inbox y del estado. |
| `estres.py` | No | Prueba de estrés: muchas consultas, con o sin hilos, con tiempos y un reintento. |
| `chatbot.py` | No | Preguntas una por una desde la consola. |
| `menu.py` | No | Menú que agrupa el flujo oficial, el estrés y el chatbot. |
| `tests/pruebas_locales.py` | No | Pruebas automáticas con un n8n simulado. |

```text
inbox/consulta_001.txt ─┐
                        ▼
                 processor.py ──POST {id, question}──▶ n8n ──▶ Gemini
                        ▲                               │
                        └────── JSON de respuesta ◀─────┘
                        │
              consultas.py valida el contrato
                        │
                        ▼
                data/state.json  (diccionario {id: resultado})
```

## 2. `processor.py` paso a paso

Se ejecuta con `python processor.py`. La última línea del archivo es:

```python
if __name__ == "__main__":
    ejecutar(getConfig())
```

Es decir: primero lee la configuración y después ejecuta todo el flujo.

### 2.1. Constantes

```python
BASE_DIR = Path(__file__).resolve().parent      # carpeta del proyecto
FINALIZADOS = ["resolved", "needs_review"]      # estados que NO se vuelven a enviar
```

`BASE_DIR` hace que las rutas funcionen aunque el programa se ejecute desde otra carpeta.

### 2.2. Las funciones, en el orden en que se usan

| # | Función | Recibe | Devuelve | Para qué sirve |
|---|---|---|---|---|
| 1 | `getConfig()` | — | `dict` con la configuración | Lee `config.json`; si no existe, usa `config.example.json` y avisa. Si el JSON está roto o falta `webhook_url`, `inbox_dir` o `state_file`, termina con un mensaje claro. |
| 2 | `ejecutar(config)` | la configuración | — | Coordina todo el recorrido (ver 2.3). |
| 3 | `cargarEstado(stateFile)` | ruta de `state.json` | `dict` | Si el archivo no existe devuelve `{}`. Si está corrupto o no es un diccionario, lanza `ValueError` **sin tocar el archivo**. |
| 4 | `getConsultas(inbox_dir)` | carpeta del inbox | `{id: pregunta}` | Lee cada `.txt` (ordenados). El id es el nombre sin extensión. Si un archivo no se puede leer, lo deja como `""` para registrarlo como error. |
| 5 | `enviarConsultas(consultas, estado, url, stateFile)` | todo lo anterior | — | Recorre las consultas: saltea las finalizadas, procesa las demás y guarda el estado después de **cada una**. |
| 6 | `procesarConsulta(id, pregunta, url)` | una consulta | `dict` resultado | Procesa **una** consulta (ver 2.4). |
| 7 | `registrarError(id, motivo)` | id y texto | `{"id", "status": "error", "reason"}` | Arma el registro de un fallo técnico. |
| 8 | `guardarEstado(stateFile, estado)` | ruta y diccionario | — | Escribe primero `state.json.tmp` y después lo reemplaza con `os.replace`. Si el programa se corta mientras escribe, el `state.json` anterior queda intacto. |

### 2.3. Qué hace `ejecutar(config)`

1. Arma las rutas: `BASE_DIR / config["inbox_dir"]` y `BASE_DIR / config["state_file"]`.
2. `cargarEstado(...)`: si lanza `ValueError` (estado corrupto), termina con `sys.exit("ERROR: …")` **sin enviar nada y sin sobrescribir**.
3. `getConsultas(...)`: si el inbox está vacío, imprime `Inbox vacío…` y termina.
4. Imprime `Cantidad de consultas: N`.
5. Llama a `enviarConsultas(...)`.

### 2.4. Qué hace `procesarConsulta(id, pregunta, url)`

```python
if pregunta == "":                                  # 1) vacía → error, NO se envía
    return registrarError(id_consulta, "La consulta está vacía, no se envió a n8n")
try:
    respuesta = call_n8n(webhook_url, {"id": id_consulta, "question": pregunta})   # 2) POST
    Consulta(respuesta, id_consulta).validar()      # 3) valida el contrato
    return respuesta                                # 4) válida → se guarda tal cual
except WebhookError as e:                           # conexión, HTTP 4xx/5xx, JSON inválido
    return registrarError(id_consulta, str(e))
except ValueError as e:                             # no cumple el contrato
    return registrarError(id_consulta, f"Respuesta inválida de n8n: {e}")
```

Hay dos tipos de error, y los dos terminan en `status: "error"`:

- **`WebhookError`**: el problema está en la comunicación (n8n apagado, HTTP 500, timeout, etc.).
- **`ValueError`**: n8n respondió, pero la respuesta no cumple el contrato.

### 2.5. Qué hace `enviarConsultas(...)` con cada consulta

```text
¿estado[id].status es resolved o needs_review?
   ├─ Sí → imprime [SKIP] y pasa a la siguiente
   └─ No (nueva o con error) → procesarConsulta → estado[id] = resultado → guardarEstado
                                → imprime [OK] status   o   [ERROR] motivo
```

Por eso:

- Una consulta **finalizada** no se vuelve a enviar nunca (RN-08).
- Una consulta en **error** se vuelve a intentar en la **siguiente ejecución**, una sola vez por ejecución (DD-08). No hay ciclos infinitos.
- Si el programa se corta a mitad de camino, lo ya procesado queda guardado (DD-09).

### 2.6. Ejemplo de salida

```text
Cantidad de consultas: 4
[SKIP]  consulta_001: ya está resolved
[ERROR] consulta_002: La consulta está vacía, no se envió a n8n
[ERROR] consulta_003: El Webhook devolvió HTTP 500
[OK]    consulta_004: needs_review
```

### 2.7. Cómo queda `data/state.json`

```json
{
  "consulta_004": {
    "id": "consulta_004", "category": "cursos", "status": "resolved",
    "answer": "Sí, Programación Inicial es gratuito.", "reason": null, "sources": ["cursos"]
  },
  "consulta_013": {
    "id": "consulta_013", "status": "error", "reason": "La consulta está vacía, no se envió a n8n"
  }
}
```

## 3. `consultas.py`: la clase `Consulta`

`Consulta(respuesta, idEsperado).validar()` lanza `ValueError` con **todos** los problemas encontrados, separados por `;`. Si la respuesta es correcta, devuelve `True`.

| Método | Qué controla |
|---|---|
| `validar()` | Que sea un `dict`. Después llama a los demás métodos. Si faltan campos, corta ahí. |
| `validarCampos()` | Que estén los 6 campos (`id`, `category`, `status`, `answer`, `reason`, `sources`) y ninguno más. |
| `validarId()` | Que `id` sea igual al enviado. |
| `validarCategoria()` | Que sea `institucion`, `cursos`, `inscripciones`, `horarios`, `calendario`, `certificaciones` o `fuera_de_alcance`. |
| `validarStatus()` | Solo `resolved` o `needs_review` (`error` lo pone Python, nunca Gemini). |
| `validarSources()` | Que sea lista, con fuentes permitidas (`horarios` y `fuera_de_alcance` **no** son fuentes) y sin repetidos. |
| `validarCoherencia()` | `resolved` → `answer` con texto, `reason` null y al menos 1 fuente. `needs_review` → `answer` null y `reason` con texto. |

> La validación comprueba la **forma**, no la **verdad**. Si Gemini responde algo incorrecto pero bien formado (como en consulta_011), Python lo acepta. Por eso las pruebas revisan el contenido a mano.

## 4. `http_client.py`: `call_n8n` (provisto por el curso)

Envía `{"id", "question"}` por POST con un timeout de 90 s y devuelve el JSON como `dict`. Ante cualquier problema lanza `WebhookError` con un mensaje comprensible:

| Situación | Mensaje |
|---|---|
| HTTP 4xx/5xx | `El Webhook devolvió HTTP 500` |
| n8n apagado / sin conexión / timeout | `No se pudo leer la respuesta del Webhook: …` |
| El cuerpo no es JSON | `El Webhook devolvió JSON inválido` |
| JSON que no es objeto | `La respuesta del Webhook debe ser un objeto JSON` |

No reintenta ni valida el contrato: eso lo decide nuestro código.

## 5. Módulos extra (fuera del flujo oficial)

Los tres módulos **reutilizan** las funciones de `processor.py` (`procesarConsulta`, `cargarEstado`, `guardarEstado`, `getConsultas`, `getConfig`). Por eso validan con el mismo contrato. Cada uno guarda en **su propio archivo de estado**, así nunca se mezcla con `data/state.json` (RNF-03).

### 5.1. `estres.py`: pruebas de estrés con hilos y cola

**Para qué sirve:** ver cómo se comporta el sistema con muchas consultas (`inbox-pro/`, 50 archivos) y comparar el envío secuencial con el envío en paralelo.

```powershell
python estres.py              # secuencial, continúa el estado anterior
python estres.py 2            # 2 hilos
python estres.py 2 --cero     # 2 hilos, borrando antes data/state_pro.json
```

**Recorrido de `ejecutarEstres(config, hilos, reiniciar)`:**

1. Si `reiniciar`, borra **solo** `data/state_pro.json`.
2. Carga el estado de estrés y las consultas de `inbox-pro/`.
3. `seleccionarPendientes(...)`: separa las nuevas o con error de las finalizadas (que cuenta como omitidas).
4. **Primera vuelta:**
   - con `hilos = 1`, `enviarConsultas(...)` las envía de a una, en orden;
   - con `hilos > 1`, `enviarEnParalelo(...)` las envía en paralelo (ver más abajo).
5. **Segunda vuelta:** `reintentarFallidas(...)` espera `espera_reintento_segundos` (60 s por defecto) y reintenta **una sola vez**, **en secuencia**, las que fallaron por comunicación.
6. `mostrarResumen(...)`: cantidades por estado, reintentos, recuperadas y tiempos (promedio, mínimo, máximo, consulta más lenta y duración total).

**Cómo funcionan los hilos y la cola (`enviarEnParalelo`):**

```python
with ThreadPoolExecutor(max_workers=hilos) as pool:
    futuros = {pool.submit(procesarConTiempo, id, pregunta, url): id for id, pregunta in pendientes.items()}
    for futuro in as_completed(futuros):
        resultado, segundos = futuro.result()
        registrarResultado(estado, informe, stateFile, futuros[futuro], resultado, segundos)
```

- `pool.submit` pone **todas** las consultas en una **cola** interna del `ThreadPoolExecutor`.
- Hay `hilos` trabajadores. Cada uno toma la siguiente consulta libre de la cola, la envía a n8n y, cuando termina, toma otra.
- `as_completed` entrega los resultados **en el orden en que terminan**, no en el del inbox. Por eso la consola (y el `state_pro.json`) pueden mostrar `estres_002` antes que `estres_001`.
- **Solo el hilo principal guarda e imprime** (`registrarResultado`). Los hilos solo hacen la llamada HTTP. Así, dos hilos nunca escriben el archivo al mismo tiempo y no se corrompe.
- Los reintentos son siempre secuenciales, para no volver a saturar el límite de Gemini.

**Qué registra cada consulta en el informe:** `procesarConTiempo` mide con `time.perf_counter()` cuánto tardó el viaje completo Python → n8n → Gemini → n8n → Python. Las consultas vacías no se miden ni se reintentan.

**Resultado observado (10/12):** con hilos, 36 de 48 consultas enviadas fallaron con HTTP 500. Esto confirma que la concurrencia satura la capa gratuita de Gemini, y es el motivo por el que el flujo oficial es secuencial (DD-05).

### 5.2. `chatbot.py`: preguntas por consola

**Para qué sirve:** probar o demostrar el sistema escribiendo preguntas, sin crear archivos en `inbox/`.

```powershell
python chatbot.py
Vos: ¿Cuánto dura Programación Inicial?
Bot (1.42 s): Programación Inicial dura ocho semanas.
     Fuentes: cursos
Vos: salir
```

**Cómo funciona `ejecutarChatbot(config)`:**

1. Carga el historial de `data/chatbot.json` (si está corrupto, termina sin tocarlo).
2. Bucle: pide una consulta con `input("Vos: ")`.
   - `salir`, `exit` o `q` (o Ctrl+C) → termina.
   - Si está vacía → "Ingresá una consulta válida." y **no llama a n8n**.
3. `siguienteId(historial)` genera `chat_001`, `chat_002`, … según lo ya guardado.
4. Llama a `processor.procesarConsulta(...)`, la misma función del flujo oficial, y mide el tiempo.
5. `mostrarRespuesta(...)`:
   - `resolved` → muestra la respuesta y las fuentes;
   - `needs_review` → "Tu consulta fue derivada a una persona del equipo" + motivo;
   - `error` → "No pude procesar tu consulta por un problema técnico" + detalle.
6. Guarda `{"question": …, **resultado}` en `data/chatbot.json` después de cada pregunta.

Cada pregunta del chatbot se procesa sola, sin memoria de las anteriores: Gemini no recibe la conversación previa.

### 5.3. `menu.py`: menú de ejecución

```text
=========== SIGC - Procesador de consultas ===========
1) Flujo oficial                 (inbox/     -> data/state.json)
2) Prueba de estrés, secuencial  (inbox-pro/ -> data/state_pro.json)
3) Prueba de estrés, 2 hilos     (inbox-pro/ -> data/state_pro.json)
4) Chatbot ;)                   (preguntas por consola -> data/chatbot.json)
0) Salir
```

- Opción 1 → `processor.ejecutar(config)`.
- Opciones 2 y 3 → preguntan si se empieza de cero (borra solo `state_pro.json`) y llaman a `estres.ejecutarEstres(config, hilos)` con 1 o `HILOS_PARALELO = 2` hilos.
- Opción 4 → `chatbot.ejecutarChatbot(config)`.

### 5.4. `tests/pruebas_locales.py`

```powershell
python -m unittest tests.pruebas_locales -v
```

Levanta un **Webhook simulado** en `127.0.0.1` que devuelve respuestas controladas (válidas, HTTP 500, JSON roto, contrato incumplido…). Cada prueba usa una carpeta temporal con su propio inbox y estado, así que no toca los datos del proyecto ni consume cuota de Gemini. Las 17 pruebas están descritas en `docs/pruebas.md`, sección 4.

## 6. Preguntas frecuentes (para la defensa)

| Pregunta | Respuesta corta |
|---|---|
| ¿Qué pasa si ejecuto dos veces? | La segunda vez saltea (`[SKIP]`) las `resolved`/`needs_review` y solo reenvía las que están en `error` o son nuevas. |
| ¿Qué pasa si n8n está apagado? | Cada consulta pendiente queda en `error` con "No se pudo leer la respuesta del Webhook…". Lo anterior se conserva. Al encender n8n y volver a ejecutar, se recuperan. |
| ¿Qué pasa si `state.json` está roto? | El programa termina con "ERROR: … corrupto" **sin modificarlo** y sin enviar nada. |
| ¿Por qué no se reintenta en la misma ejecución? | Por simplicidad del procesador oficial (DD-08). El reintento sería útil: en `estres.py` recupera fallos transitorios sin volver a ejecutar (ver `docs/pruebas.md`, sección 5). Queda como mejora recomendada. |
| ¿Por qué no se usan hilos en el flujo oficial? | Con hilos, Gemini devolvió muchos HTTP 500 (límite de la capa gratuita). Secuencial es más simple y confiable (DD-05). |
| ¿Diferencia entre `needs_review` y `error`? | `needs_review` lo decide Gemini: la consulta se procesó bien, pero necesita una persona. `error` lo pone Python: falló algo técnico y se reintentará. |
| ¿Quién valida que la respuesta sea verdadera? | Nadie automáticamente: Python valida la forma. El contenido se revisa en las pruebas contra la base de conocimiento. |
| ¿Dónde está la clave de Gemini? | Solo en la credencial de n8n. No está en el código, en `config.json` ni en `workflow.json`. |
