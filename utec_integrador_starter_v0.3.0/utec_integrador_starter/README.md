# SIGC — Sistema Inteligente de Gestión de Consultas

Prototipo del proyecto integrador de UTEC para **Centro Horizonte**, una institución educativa ficticia. Lee consultas desde archivos de texto, las envía a un workflow de **n8n** que usa **Gemini** con la documentación institucional y guarda, para cada una, una **respuesta respaldada**, una **derivación a revisión humana** o un **error técnico** que se reintenta en la siguiente ejecución.

**Integrantes:** Mariana Calimaris · Santiago Roldán · Fernando Etchemendy

## Documentación

| Documento | Contenido |
|---|---|
| [Diseño](docs/diseno.md) | Recorrido, responsabilidades, política de estados, contrato, prompt y decisiones |
| [Bitácora](docs/bitacora.md) | Sesiones, contribuciones, decisiones y uso de IA |
| [Pruebas](docs/pruebas.md) | Casos, resultados y comparación antes/después de la modificación |
| [processor.py](docs/processor.md) · [Manual del código](docs/manual_codigo.md) | Explicación del código |
| [Presentación](presentacion/README.md) | Presentación, videos y guion de la demostración |

Material del starter: [guía de inicio](guia_de_inicio.md) · [especificación técnica](especificacion_tecnica.md) · [criterios](criterios_evaluacion.md).

## Cómo funciona

```text
inbox/*.txt → processor.py → POST {id, question} → n8n (lee knowledge_base.md) → Gemini
            ← JSON {id, category, status, answer, reason, sources} ←
processor.py valida el contrato (consultas.py) → data/state.json
```

| Estado | Significado |
|---|---|
| `resolved` | Respondida con información explícita de la base y al menos una fuente |
| `needs_review` | Ambigua, sin información suficiente, fuera de alcance o requiere una persona |
| `error` | Fallo técnico registrado por Python (vacía, conexión, HTTP, contrato incumplido) |

Las consultas `resolved` y `needs_review` no se vuelven a enviar. Las que quedan en `error` se reintentan en la próxima ejecución.

## Configuración desde una copia limpia

Requisitos: Docker con Compose v2, Python 3.11+ y una clave gratuita de Gemini ([Google AI Studio](https://aistudio.google.com/apikey)).

1. `docker compose up -d --wait` y abrir <http://localhost:5678> para crear la cuenta local.
2. Crear la credencial **Google Gemini (PaLM) API** con la clave propia.
3. **Import from File →** `workflow.json`. En el nodo **Procesar con Gemini**, elegir la credencial propia.
4. Publicar el workflow (URL: `http://localhost:5678/webhook/consultas`).
5. `Copy-Item config.example.json config.json`.

## Ejecución

```powershell
python processor.py          # flujo oficial
python menu.py               # extras: estrés (secuencial o con 2 hilos) y chatbot
```

Para detener n8n: `docker compose stop`. No usen `down -v`, porque borra el volumen con la cuenta, las credenciales y el workflow.

## Reproducir las pruebas

```powershell
python -m unittest tests.pruebas_locales -v                              # 17 pruebas técnicas, sin n8n
Rename-Item data\state.json state_anterior.json -ErrorAction SilentlyContinue
python processor.py                                                      # línea de base nueva con Gemini
```

Comparar `data/state.json` con los resultados esperados de [docs/pruebas.md](docs/pruebas.md).

## Limitaciones conocidas

- Python valida la **forma** del contrato, no la veracidad del contenido. consulta_011 se resolvía mal hasta el ajuste del prompt.
- Gemini confunde las categorías `horarios` y `calendario`.
- La cuota gratuita de Gemini produce HTTP 500 con muchas consultas seguidas. El flujo oficial hace un intento por ejecución, por simplicidad; el reintento controlado de `estres.py` queda como mejora recomendada.
- Solo datos sintéticos.

## Seguridad

`config.json`, `data/*.json` y los archivos de claves están en `.gitignore`. `workflow.json` contiene solo la referencia a la credencial, no la clave.
