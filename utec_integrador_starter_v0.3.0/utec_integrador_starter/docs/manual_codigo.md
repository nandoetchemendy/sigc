# Manual del código — SIGC

Guía rápida para que todo el equipo pueda ejecutar y explicar el código. El funcionamiento de `processor.py`, función por función, está en [processor.md](processor.md).

## 1. Archivos

| Archivo | Qué hace |
|---|---|
| `processor.py` | **Flujo oficial:** lee el inbox, envía a n8n, valida y guarda en `data/state.json`. |
| `consultas.py` | Clase `Consulta`: valida el contrato de la respuesta. |
| `http_client.py` | `call_n8n`: hace el POST al Webhook (provisto por el curso). |
| `config.json` | URL del Webhook y rutas del inbox y del estado (copia de `config.example.json`). |
| `estres.py`, `chatbot.py`, `menu.py` | Módulos extra para pruebas y demostración (sección 4). |
| `tests/pruebas_locales.py` | 17 pruebas automáticas con un n8n simulado. |

## 2. Cómo se ejecuta

```powershell
docker compose up -d --wait        # n8n con el workflow publicado
python processor.py                # flujo oficial
python -m unittest tests.pruebas_locales -v
```

Salida del flujo oficial:

```text
Cantidad de consultas: 13
[SKIP]  consulta_001: ya está resolved
[OK]    consulta_010: needs_review
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n
```

## 3. Validación del contrato (`consultas.py`)

`Consulta(respuesta, id).validar()` lanza `ValueError` con todos los problemas encontrados. Comprueba:

- los 6 campos, sin campos extra, y el `id` igual al enviado;
- que `category`, `status` y `sources` tengan valores permitidos, sin fuentes repetidas;
- coherencia: `resolved` lleva `answer`, `reason` nulo y al menos una fuente; `needs_review` lleva `reason` y `answer` nulo.

Valida la **forma**, no la **verdad**: el contenido se revisa en las pruebas.

## 4. Módulos extra

No forman parte del flujo oficial. Reutilizan las funciones de `processor.py` y cada uno guarda en su propio archivo de estado.

- **`estres.py`:** envía las 50 consultas de `inbox-pro/` en forma secuencial o con hilos (`python estres.py 2`), mide tiempos y reintenta una vez los fallos de comunicación. Con hilos, la API de Gemini devolvió muchos HTTP 500; por eso el flujo oficial es secuencial.
- **`chatbot.py`:** permite hacer preguntas por consola, sin crear archivos. Guarda la conversación en `data/chatbot.json`.
- **`menu.py`:** menú con el flujo oficial, el estrés secuencial o con 2 hilos, y el chatbot.

## 5. Preguntas frecuentes

| Pregunta | Respuesta |
|---|---|
| ¿Qué pasa si ejecuto dos veces? | Saltea las `resolved`/`needs_review` y solo reenvía las que están en `error` o son nuevas. |
| ¿Y si n8n está apagado? | Las consultas quedan en `error` y se recuperan al volver a ejecutar con n8n activo. |
| ¿Y si `state.json` está roto? | El programa informa el problema y termina sin modificarlo. |
| ¿`needs_review` es lo mismo que `error`? | No. `needs_review` lo decide Gemini (hace falta una persona); `error` lo registra Python ante un fallo técnico. |
| ¿Por qué no reintenta en la misma ejecución? | Por simplicidad. El reintento de `estres.py` es útil y queda como mejora recomendada. |
| ¿Dónde está la clave de Gemini? | Solo en la credencial de n8n. |
