# Presentación y demostración — SIGC

**Enlace a la presentación:** _[pegar aquí el enlace accesible a la presentación]_

Integrantes: Mariana Calimaris · Santiago Roldán · Fernando Etchemendy. Los tres participan en la presentación y deben poder explicar el código, el workflow, el uso de Gemini y las decisiones del equipo.

## Guion (≈15 minutos)

| # | Tema | Contenido | Apoyo |
|---|---|---|---|
| 1 | Problema | Centro Horizonte recibe consultas. Algunas se pueden responder con la documentación y otras necesitan una persona. Riesgo: que la IA invente información. | `docs/diseno.md` §1 |
| 2 | Solución | Recorrido inbox → Python → n8n → Gemini → Python → `state.json`. Responsabilidades de cada componente. | `docs/diseno.md` §2–3 |
| 3 | Política y contrato | `resolved` / `needs_review` / `error`. Contrato JSON y validación en `consultas.py`. | `docs/diseno.md` §4–5 |
| 4 | Workflow y prompt | Siete nodos, la base completa en el contexto, protección frente a instrucciones no autorizadas, normalización en JavaScript. | `workflow.json`, `docs/diseno.md` §6 |
| 5 | Decisiones | DD-05 secuencial, DD-08 un intento por ejecución, DD-09 guardado atómico tras cada consulta, DD-14 estados separados. | `docs/diseno.md` §7 |
| 6 | **Demostración** | Ver abajo. | Terminal + n8n |
| 7 | Resultados de las pruebas | 11/12 decisiones correctas y 12/12 contratos válidos. Fallo en 011. Categorías 002/009. Casos propios 013–023. Técnicas: 17/17 OK. | `docs/pruebas.md` §2–4 |
| 8 | Modificación evaluada | Reintento controlado: recupera fallos transitorios en la misma ejecución, sin ciclos. Está en estrés; en el flujo oficial no se incorporó por simplicidad y queda como mejora recomendada. Comparación con Gemini pendiente. | `docs/pruebas.md` §5 |
| 9 | Módulos extra | Estrés con hilos y cola (`ThreadPoolExecutor`), chatbot, menú. | `docs/manual_codigo.md` §5 |
| 10 | Limitaciones y aprendizajes | Validar la forma no garantiza la verdad; límites de cuota; uso de IA y su verificación. | README, `docs/bitacora.md` |

## Preparación (antes de la defensa)

```powershell
docker compose up -d --wait                       # n8n activo con el workflow publicado
Copy-Item config.example.json config.json -ErrorAction SilentlyContinue
Rename-Item data\state.json state_previo.json -ErrorAction SilentlyContinue   # empezar limpio
```

Tener abiertos: la terminal en la carpeta del proyecto, n8n (<http://localhost:5678>) en la pestaña *Executions* y `knowledge/knowledge_base.md`.

## Demostración

### 1. Consulta resuelta con información respaldada

```powershell
python processor.py
```

Mostrar en `data/state.json` la `consulta_004` ("¿Programación Inicial tiene costo?") → `resolved`, `answer` "Sí, Programación Inicial es gratuito.", `sources: ["cursos"]`. Señalar la frase "Es gratuito." en la sección *Cursos* de la base.

### 2. Consulta derivada a revisión humana

En el mismo `state.json`, mostrar `consulta_010` ("¿Cómo me inscribo y puedo pagar en cuotas?") → `needs_review`, `answer: null` y un `reason` que explica que no hay información sobre cuotas. Remarcar que se deriva **toda** la consulta aunque la primera parte tenga respuesta (sin respuestas parciales).

Alternativa en vivo: `python chatbot.py` → "¿Cuánto dura el curso?" → derivada por ambigua.

### 3. Fallo técnico y recuperación

```powershell
python processor.py                 # todo aparece como [SKIP]: persistencia
docker compose stop                 # simular la caída de n8n
New-Item inbox\consulta_demo.txt -Value "¿Cuándo comienza Herramientas Digitales?" -Force
python processor.py                 # [ERROR] consulta_demo: No se pudo leer la respuesta del Webhook...
docker compose up -d --wait         # restablecer n8n
python processor.py                 # [OK] consulta_demo: resolved; el resto [SKIP]
Remove-Item inbox\consulta_demo.txt
```

Puntos a remarcar: las consultas anteriores no se perdieron ni se reenviaron, y el error quedó con un motivo comprensible. La recuperación no requirió cambiar nada.

### 4. (Opcional) Pruebas automáticas y estrés

```powershell
python -m unittest tests.pruebas_locales -v    # 17 pruebas, sin Gemini
python menu.py                                 # opción 3: estrés con 2 hilos
```

## Después de la demostración

```powershell
Move-Item data\state_previo.json data\state.json -Force -ErrorAction SilentlyContinue
```

## Reparto sugerido

| Integrante | Partes |
|---|---|
| Mariana Calimaris | _a definir por el equipo_ |
| Santiago Roldán | Procesador Python, validación, persistencia, módulos extra, pruebas técnicas |
| Fernando Etchemendy | Workflow de n8n, integración con Gemini y prompt |
