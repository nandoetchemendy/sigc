# SIGC — Sistema Inteligente de Gestión de Consultas

Prototipo del proyecto integrador de UTEC para **Centro Horizonte**, una institución educativa ficticia. Lee consultas desde archivos de texto, las envía a un workflow de **n8n** que usa **Gemini** con la documentación institucional y, para cada una, guarda una **respuesta respaldada**, una **derivación a revisión humana** o un **error técnico** que se reintenta en la siguiente ejecución.

## Integrantes

- Mariana Calimaris
- Santiago Roldán
- Fernando Etchemendy

## Documentación

| Documento | Contenido |
|---|---|
| [Diseño](docs/diseno.md) | Recorrido de una consulta, responsabilidades, política de estados, contrato, prompt y decisiones |
| [Bitácora](docs/bitacora.md) | Sesiones de trabajo, contribuciones de cada integrante, decisiones y uso de IA |
| [Pruebas](docs/pruebas.md) | Casos funcionales y técnicos, resultados y comparación de la modificación |
| [Manual del código](docs/manual_codigo.md) | Explicación de `processor.py`, la validación y los módulos extra |
| [Presentación](presentacion/README.md) | Presentación y guion de la demostración |
| [Guía de inicio](guia_de_inicio.md) · [Especificación técnica](especificacion_tecnica.md) · [Criterios](criterios_evaluacion.md) | Material oficial del starter |

## Cómo funciona

```text
inbox/*.txt → processor.py → POST {id, question} → n8n (lee knowledge_base.md) → Gemini
            ← JSON {id, category, status, answer, reason, sources} ← n8n
processor.py valida el contrato (consultas.py) → data/state.json
```

1. `processor.py` lee `config.json` y el estado previo (`data/state.json`).
2. Lee cada `inbox/*.txt`. El id es el nombre del archivo sin extensión.
3. Saltea las consultas ya `resolved` o `needs_review`. Las vacías quedan en `error` sin enviarse.
4. Envía las demás a n8n con `call_n8n`. El workflow lee la base completa, consulta a Gemini y devuelve un JSON.
5. `consultas.py` valida campos, valores permitidos, id y coherencia entre `status`, `answer`, `reason` y `sources`.
6. Guarda el resultado después de cada consulta. Los fallos técnicos quedan en `error` y se reintentan en la próxima ejecución, una vez por ejecución.

| Estado | Significado |
|---|---|
| `resolved` | Gemini respondió con información explícita de la base y al menos una fuente |
| `needs_review` | Información insuficiente, consulta ambigua, varias preguntas con alguna sin respuesta, fuera de alcance o gestión humana |
| `error` | Fallo técnico registrado por Python (consulta vacía, conexión, HTTP, JSON inválido o contrato incumplido) |

Detalle completo en el [manual del código](docs/manual_codigo.md).

## Archivos

| Archivo | Rol |
|---|---|
| `processor.py` | Punto de entrada del flujo oficial |
| `consultas.py` | Clase `Consulta`: validación del contrato |
| `http_client.py` | `call_n8n` (provisto por el starter) |
| `workflow.json` | Workflow de n8n exportado, con el prompt (sin credenciales) |
| `compose.yaml` | n8n 2.46.5 con la base montada en solo lectura |
| `config.example.json` | Configuración de ejemplo, sin secretos |
| `knowledge/knowledge_base.md` | Documentación institucional sintética |
| `inbox/consulta_*.txt` | Las 12 consultas oficiales y la consulta vacía 013 |
| `estres.py`, `inbox-pro/` | *Extra:* prueba de estrés (secuencial o con hilos), con tiempos y un reintento |
| `chatbot.py` | *Extra:* preguntas por consola |
| `menu.py` | *Extra:* menú que agrupa el flujo oficial, el estrés y el chatbot |
| `tests/pruebas_locales.py` | Pruebas técnicas automáticas con un n8n simulado |

## Requisitos

- Docker con Compose v2 (o Docker Desktop).
- Python 3.11 o posterior. Solo usa la biblioteca estándar.
- Una clave gratuita de Gemini API ([Google AI Studio](https://aistudio.google.com/apikey)).

## Configuración desde una copia limpia

En PowerShell, desde la carpeta que contiene `compose.yaml`:

```powershell
# 1. Iniciar n8n
docker compose up -d --wait
docker compose ps
```

2. Abrir <http://localhost:5678> y crear la cuenta local de n8n.
3. **Credenciales → Add credential → Google Gemini (PaLM) API** y pegar la clave propia. La clave queda solo en n8n.
4. **Workflows → Import from File →** `workflow.json`.
5. Abrir el nodo **Procesar con Gemini** y seleccionar la credencial propia (la del archivo exportado no existe en otra instancia).
6. **Publicar/activar** el workflow. La URL de producción es `http://localhost:5678/webhook/consultas`.
7. Verificar la base montada:

   ```powershell
   docker compose exec n8n ls -l /files/knowledge/knowledge_base.md
   ```

8. Crear la configuración local (está en `.gitignore`):

   ```powershell
   Copy-Item config.example.json config.json
   ```

   | Clave | Uso | Valor de ejemplo |
   |---|---|---|
   | `webhook_url` | URL de producción del Webhook | `http://127.0.0.1:5678/webhook/consultas` |
   | `inbox_dir` | Carpeta de consultas | `inbox` |
   | `state_file` | Archivo de estado | `data/state.json` |
   | `inbox_pro_dir`, `state_pro_file` | Solo para `estres.py` | `inbox-pro`, `data/state_pro.json` |
   | `espera_reintento_segundos` | Espera antes del reintento de `estres.py` | `60` |

   Si `config.json` no existe, el procesador usa `config.example.json` y avisa.

## Ejecución

```powershell
python processor.py          # flujo oficial
python menu.py               # menú: oficial, estrés secuencial, estrés con 2 hilos, chatbot
python estres.py 2 --cero    # estrés con 2 hilos desde cero (solo borra data/state_pro.json)
python chatbot.py            # preguntas por consola; "salir" para terminar
```

Ejemplo de salida del flujo oficial:

```text
Cantidad de consultas: 13
[OK]    consulta_001: resolved
...
[OK]    consulta_012: needs_review
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n
```

Si se vuelve a ejecutar, las consultas finalizadas aparecen como `[SKIP]` y solo se reenvían las que están en `error`.

Para detener n8n: `docker compose stop`. No usen `docker compose down -v`, porque borra el volumen con la cuenta, las credenciales y el workflow.

## Reproducir las pruebas

**Pruebas técnicas** (no necesitan n8n ni Gemini; trabajan sobre copias temporales):

```powershell
python -m unittest tests.pruebas_locales -v
```

Resultado esperado: `Ran 17 tests … OK`. Cubren inbox vacío, consulta vacía, persistencia entre ejecuciones, ID nuevo, contrato incumplido, estado corrupto, fallo de conexión y recuperación, reintento controlado, configuración inválida, estrés con hilos y chatbot.

**Pruebas funcionales** (con n8n y Gemini):

```powershell
Rename-Item data\state.json state_anterior.json -ErrorAction SilentlyContinue   # línea de base nueva
python processor.py
python processor.py          # 2da ejecución: todo [SKIP] salvo errores
```

Comparen `data/state.json` con los resultados esperados de [docs/pruebas.md](docs/pruebas.md), sección 2.2.

**Estado corrupto (manual, sobre una copia):**

```powershell
Copy-Item data\state.json data\state_respaldo.json
Set-Content data\state.json '{"roto": ' -Encoding utf8
python processor.py          # ERROR: ... corrupto, y el archivo no cambia
Move-Item data\state_respaldo.json data\state.json -Force
```

**Fallo de n8n y recuperación:** `docker compose stop` → `python processor.py` (las pendientes quedan en `error`) → `docker compose up -d --wait` → `python processor.py` (se recuperan; las finalizadas no se reenvían).

## Limitaciones conocidas

- **Calidad del modelo:** consulta_011 ("¿Habrá cursos presenciales en enero de 2027?") se resolvió cuando debía derivarse. Además, Gemini confunde a veces las categorías `horarios` y `calendario`. Python valida la forma del contrato, no la veracidad.
- **Cuota de Gemini:** con muchas consultas o con hilos aparecen HTTP 500 (36 de 48 en la prueba de estrés). El flujo oficial es secuencial y los errores se recuperan volviendo a ejecutar.
- **Reintentos manuales:** el flujo oficial hace un intento por consulta y por ejecución, por simplicidad. Hay que volver a ejecutar para recuperar los errores. El reintento controlado de `estres.py` resolvería esto y queda como mejora recomendada.
- **Comparación pendiente:** la reejecución de las 12 consultas después de la modificación no pudo hacerse con Gemini el 14/12 (n8n detenido). Ver [docs/pruebas.md](docs/pruebas.md), sección 5.6.
- El chatbot no conserva el contexto de la conversación: cada pregunta se procesa sola.
- Solo datos sintéticos. No se envían correos ni se responde a personas reales.

## Seguridad

`config.json`, `data/*.json`, `.env` y archivos de claves están en `.gitignore`. `workflow.json` contiene solo la **referencia** a la credencial (id y nombre), sin la clave. No se publican el volumen de n8n ni el estado local.
