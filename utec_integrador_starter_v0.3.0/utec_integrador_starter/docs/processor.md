# Documentación de `processor.py`

`processor.py` es el **programa principal del flujo oficial** del SIGC. Lee las consultas de `inbox/`, las envía al workflow de n8n, valida cada respuesta y guarda el resultado en `data/state.json`.

```powershell
python processor.py
```

## 1. Vista general

```text
ejecutar(getConfig())
 ├─ getConfig()                 lee config.json (o config.example.json)
 ├─ cargarEstado()              lee data/state.json  ({} o ERROR si está corrupto)
 ├─ getConsultas()              lee inbox/*.txt      → {id: pregunta}
 └─ enviarConsultas()           por cada consulta:
      ├─ ¿resolved/needs_review? → [SKIP]
      ├─ procesarConsulta()
      │    ├─ vacía              → registrarError()
      │    ├─ call_n8n()         → WebhookError → registrarError()
      │    └─ Consulta.validar() → ValueError   → registrarError()
      ├─ estado[id] = resultado
      ├─ guardarEstado()         (después de cada consulta)
      └─ imprime [OK] o [ERROR]
```

En el orden en que se ejecutan:

| Función | Qué hace | Devuelve |
|---|---|---|
| `getConfig()` | Lee `config.json` (o `config.example.json` si no existe) y verifica que tenga `webhook_url`, `inbox_dir` y `state_file`. Si algo falla, termina el programa con un mensaje claro. | `dict` con la configuración |
| `ejecutar()` | Es el "director" del flujo: arma las rutas, carga el estado, lee el inbox y manda a enviar las consultas. Si el estado está corrupto o el inbox está vacío, termina sin enviar nada. | — |
| `cargarEstado()` | Lee `data/state.json` con los resultados de ejecuciones anteriores. Si no existe, empieza de cero; si está corrupto, avisa sin modificarlo. | `dict` de estados |
| `getConsultas()` | Lee todos los `.txt` del inbox, en orden, y usa el nombre del archivo como id. Los archivos vacíos o ilegibles quedan como `""`. | `{id: pregunta}` |
| `enviarConsultas()` | Recorre las consultas: saltea las ya `resolved`/`needs_review` (`[SKIP]`), procesa las nuevas o con error, guarda el estado después de cada una e imprime `[OK]` o `[ERROR]`. | — |
| `procesarConsulta()` | Procesa **una** consulta: si está vacía la marca como error sin enviarla; si no, la envía a n8n con `call_n8n` y valida la respuesta con `Consulta`. Cualquier fallo lo convierte en un registro de error. | `dict` resultado (respuesta válida o error) |
| `registrarError()` | Arma el registro de un fallo técnico con `status: "error"` y el motivo. | `{"id", "status": "error", "reason"}` |
| `guardarEstado()` | Guarda todo el estado en `data/state.json` de forma segura: escribe primero un `.tmp` y después lo reemplaza, para no corromper el archivo si se corta el programa. | — |

## 2. Importaciones y constantes

```python
import json, os, sys
from pathlib import Path

from consultas import Consulta
from http_client import WebhookError, call_n8n

BASE_DIR = Path(__file__).resolve().parent
FINALIZADOS = ["resolved", "needs_review"]
```

- `json`: lee y escribe la configuración y el estado.
- `os`: usa `os.replace` para el guardado seguro.
- `sys`: usa `sys.exit` para terminar con un mensaje de error.
- `Path`: arma las rutas.
- `Consulta` (`consultas.py`) valida el contrato de respuesta.
- `call_n8n` y `WebhookError` (`http_client.py`, provistos por el curso) hacen el POST al Webhook e informan los fallos de comunicación.
- `BASE_DIR` es la carpeta donde está `processor.py`. Todas las rutas de la configuración se toman relativas a ella, así el programa funciona aunque se ejecute desde otra carpeta.
- `FINALIZADOS` son los estados que **no se vuelven a enviar** (RN-08).

## 3. Funciones

### 3.1. `getConfig()`

```python
def getConfig():
    archivo = BASE_DIR / "config.json"
    if not archivo.exists():
        print("Aviso: no existe config.json, se usa config.example.json.")
        archivo = BASE_DIR / "config.example.json"
    try:
        with open(archivo, encoding="utf-8") as f:
            config = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"ERROR: no se pudo leer {archivo.name}: {e}")
    for clave in ["webhook_url", "inbox_dir", "state_file"]:
        if not config.get(clave):
            sys.exit(f"ERROR: falta '{clave}' en {archivo.name}")
    return config
```

1. Busca `config.json`. Si no existe, avisa y usa `config.example.json`.
2. Si el archivo no se puede abrir o no es JSON válido, termina con `ERROR: no se pudo leer …`.
3. Comprueba que existan y no estén vacíos `webhook_url`, `inbox_dir` y `state_file`. Si falta alguno, termina con `ERROR: falta '…'`.
4. Devuelve la configuración como diccionario.

Se ejecuta **antes** de tocar el estado, así una configuración mala nunca modifica `state.json` (RF-01).

### 3.2. `getConsultas(inbox_dir)`

```python
def getConsultas(inbox_dir):
    if not inbox_dir.is_dir():
        sys.exit(f"ERROR: no existe la carpeta {inbox_dir}")
    consultas = {}
    for archivo in sorted(inbox_dir.glob("*.txt")):
        try:
            consultas[archivo.stem] = archivo.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            print(f"Aviso: no se pudo leer {archivo.name}")
            consultas[archivo.stem] = ""
    return consultas
```

- Si la carpeta no existe, termina.
- Recorre los `.txt` **ordenados**: `consulta_001`, `consulta_002`, …
- El **id** es el nombre del archivo sin extensión (`archivo.stem`): `consulta_001.txt` → `consulta_001`.
- `.strip()` quita espacios y saltos de línea. Por eso un archivo con solo espacios queda como `""`.
- Si un archivo no se puede leer (permisos, codificación), avisa y lo guarda como `""`, para que después se registre como error sin enviarse.

Ejemplo de resultado: `{"consulta_001": "¿Necesito saber programar…?", "consulta_013": ""}`.

### 3.3. `cargarEstado(stateFile)`

```python
def cargarEstado(stateFile):
    if not stateFile.exists():
        return {}
    try:
        with open(stateFile, encoding="utf-8") as f:
            estado = json.load(f)
    except (OSError, json.JSONDecodeError):
        raise ValueError(f"El archivo {stateFile} esta corrupto")
    if type(estado) != dict:
        raise ValueError(f"El archivo {stateFile} no es un diccionario")
    return estado
```

| Situación | Resultado |
|---|---|
| El archivo no existe (primera ejecución) | `{}` |
| JSON válido y es un diccionario | El diccionario guardado |
| JSON roto o ilegible | `ValueError("… esta corrupto")` |
| JSON válido pero no es diccionario (p. ej. una lista) | `ValueError("… no es un diccionario")` |

La función **solo lee**: nunca escribe ni borra el archivo. Así, un estado corrupto no se sobrescribe en silencio (RF-02). El `ValueError` lo atrapa `ejecutar()`.

### 3.4. `guardarEstado(stateFile, estado)`

```python
def guardarEstado(stateFile, estado):
    stateFile.parent.mkdir(parents=True, exist_ok=True)
    temporal = str(stateFile) + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)
    os.replace(temporal, stateFile)
```

1. Crea la carpeta `data/` si no existe.
2. Escribe todo el estado en `data/state.json.tmp`. `ensure_ascii=False` conserva las tildes legibles e `indent=2` lo hace fácil de leer.
3. `os.replace` reemplaza `state.json` por el `.tmp` en un solo paso.

**Por qué con un temporal:** si el programa se corta mientras escribe, el que queda a medias es el `.tmp`. El `state.json` anterior queda intacto (DD-09). `data/*.tmp` está en `.gitignore`.

### 3.5. `registrarError(id_consulta, motivo)`

```python
def registrarError(id_consulta, motivo):
    return {"id": id_consulta, "status": "error", "reason": motivo}
```

Arma el registro de un **fallo técnico**. `error` lo pone siempre Python, nunca Gemini. Las consultas en `error` se vuelven a intentar en la próxima ejecución.

### 3.6. `procesarConsulta(id_consulta, pregunta, webhook_url)`

```python
def procesarConsulta(id_consulta, pregunta, webhook_url):
    if pregunta == "":
        return registrarError(id_consulta, "La consulta está vacía, no se envió a n8n")
    try:
        respuesta = call_n8n(webhook_url, {"id": id_consulta, "question": pregunta})
        Consulta(respuesta, id_consulta).validar()
        return respuesta
    except WebhookError as e:
        return registrarError(id_consulta, str(e))
    except ValueError as e:
        return registrarError(id_consulta, f"Respuesta inválida de n8n: {e}")
```

Procesa **una** consulta y siempre devuelve un diccionario. Nunca lanza excepciones hacia afuera, así una consulta que falla no corta el recorrido de las demás.

| Caso | Qué pasa | Resultado |
|---|---|---|
| Pregunta vacía | No se llama a n8n | `error` "La consulta está vacía, no se envió a n8n" |
| n8n apagado, timeout, HTTP 4xx/5xx, JSON inválido | `call_n8n` lanza `WebhookError` | `error` con el mensaje (p. ej. "El Webhook devolvió HTTP 500") |
| n8n responde, pero no cumple el contrato | `Consulta.validar()` lanza `ValueError` | `error` "Respuesta inválida de n8n: falta el campo 'sources'; …" |
| Respuesta válida | Se devuelve tal cual | `resolved` o `needs_review` |

Solicitud enviada a n8n:

```json
{"id": "consulta_004", "question": "¿Programación Inicial tiene costo?"}
```

Respuesta válida esperada:

```json
{"id": "consulta_004", "category": "cursos", "status": "resolved",
 "answer": "Sí, Programación Inicial es gratuito.", "reason": null, "sources": ["cursos"]}
```

Esta función la reutilizan `estres.py` y `chatbot.py`. Por eso los tres validan con el mismo contrato.

### 3.7. `enviarConsultas(consultas, estado, webhook_url, stateFile)`

```python
def enviarConsultas(consultas, estado, webhook_url, stateFile):
    for id_consulta, pregunta in consultas.items():
        status = estado.get(id_consulta, {}).get("status")
        if status in FINALIZADOS:
            print(f"[SKIP]  {id_consulta}: ya está {status}")
            continue
        resultado = procesarConsulta(id_consulta, pregunta, webhook_url)
        estado[id_consulta] = resultado
        guardarEstado(stateFile, estado)
        if resultado["status"] == "error":
            print(f"[ERROR] {id_consulta}: {resultado['reason']}")
        else:
            print(f"[OK]    {id_consulta}: {resultado['status']}")
```

Por cada consulta del inbox, en orden:

1. Busca su estado anterior. `estado.get(id, {}).get("status")` devuelve `None` si la consulta es nueva.
2. Si ya está `resolved` o `needs_review`, imprime `[SKIP]` y **no la envía**.
3. Si es nueva o quedó en `error`, la procesa con `procesarConsulta`.
4. Guarda el resultado en el diccionario y **escribe el archivo enseguida**.
5. Imprime `[OK] estado` o `[ERROR] motivo`.

Consecuencias:

- Las consultas finalizadas no se reenvían nunca.
- Una consulta en `error` se reintenta **una vez por ejecución**, sin ciclos (DD-08).
- El envío es **secuencial**, una consulta a la vez (DD-05).
- Lo procesado queda guardado aunque el programa se interrumpa a mitad de camino.

### 3.8. `ejecutar(config)`

```python
def ejecutar(config):
    inbox_dir = BASE_DIR / config["inbox_dir"]
    state_file = BASE_DIR / config["state_file"]
    try:
        estado = cargarEstado(state_file)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
    consultas = getConsultas(inbox_dir)
    if not consultas:
        print("Inbox vacío: no hay consultas para enviar.")
        return
    print(f"Cantidad de consultas: {len(consultas)}")
    enviarConsultas(consultas, estado, config["webhook_url"], state_file)
```

1. Arma las rutas a partir de `BASE_DIR`.
2. Carga el estado. Si está corrupto, termina con `ERROR: …` **antes de enviar nada**, sin tocar el archivo.
3. Lee el inbox. Si está vacío, termina sin enviar solicitudes.
4. Informa la cantidad y envía las consultas.

### 3.9. Punto de entrada

```python
if __name__ == "__main__":
    ejecutar(getConfig())
```

Solo se ejecuta al correr `python processor.py`. Cuando otro módulo hace `import processor` (`estres.py`, `chatbot.py`, `menu.py`, las pruebas), no se dispara el flujo y solo se reutilizan las funciones.

## 4. Formato de `data/state.json`

Diccionario indexado por id:

```json
{
  "consulta_004": {"id": "consulta_004", "category": "cursos", "status": "resolved",
                   "answer": "Sí, Programación Inicial es gratuito.", "reason": null, "sources": ["cursos"]},
  "consulta_010": {"id": "consulta_010", "category": "inscripciones", "status": "needs_review",
                   "answer": null, "reason": "No hay información publicada sobre pagos en cuotas…",
                   "sources": ["inscripciones"]},
  "consulta_013": {"id": "consulta_013", "status": "error",
                   "reason": "La consulta está vacía, no se envió a n8n"}
}
```

## 5. Salida por consola

```text
Cantidad de consultas: 13
[OK]    consulta_001: resolved
[SKIP]  consulta_002: ya está resolved
[ERROR] consulta_007: No se pudo leer la respuesta del Webhook: <urlopen error [WinError 10061] …>
[OK]    consulta_010: needs_review
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n
```

| Prefijo | Significado |
|---|---|
| `[OK]` | Respuesta válida guardada (`resolved` o `needs_review`) |
| `[SKIP]` | Ya estaba finalizada; no se envió |
| `[ERROR]` | Fallo técnico guardado como `error`; se reintentará en la próxima ejecución |

## 6. Mensajes de error que terminan el programa

| Mensaje | Causa | Qué hacer |
|---|---|---|
| `ERROR: no se pudo leer config.json: …` | JSON de configuración inválido | Corregir `config.json` |
| `ERROR: falta 'webhook_url' en config.json` | Falta un parámetro | Completar la clave |
| `ERROR: no existe la carpeta …` | `inbox_dir` mal configurado | Revisar la ruta |
| `ERROR: El archivo … esta corrupto` | `state.json` dañado (no se modificó) | Revisarlo o restaurar una copia |

## 7. Lo que `processor.py` no hace

- No reintenta en la misma ejecución: hay que volver a ejecutar. Se decidió así por simplicidad; el reintento controlado de `estres.py` sería útil también aquí y queda como mejora recomendada (`docs/pruebas.md` §5).
- No mide tiempos ni muestra un resumen: eso está en `estres.py` (`procesarConTiempo`, `mostrarResumen`), y el chatbot muestra su propio tiempo.
- No envía en paralelo: los hilos están solo en `estres.py`.
- No comprueba que la respuesta sea **verdadera**: `Consulta` valida la forma del contrato. El contenido se revisa en las pruebas (`docs/pruebas.md`).
- No mueve ni borra los `.txt` del inbox (DD-07).
