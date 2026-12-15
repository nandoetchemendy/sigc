# Presentación y demostración — SIGC

- **Presentación:** [SIGC - Presentacion del proyecto .pptx](<SIGC - Presentacion del proyecto .pptx>)
- **Videos de demostración:** [Flujo oficial.mp4](<Flujo oficial.mp4>) · [Flujo con extras.mp4](<Flujo con extras.mp4>)

Integrantes: Mariana Calimaris · Santiago Roldán · Fernando Etchemendy. Los tres explican el código, el workflow, el uso de Gemini y las decisiones del equipo.

## Guion

1. **Problema:** consultas que se pueden responder con la documentación y otras que necesitan una persona. Riesgo: que la IA invente información.
2. **Solución:** inbox → Python → n8n → Gemini → Python → `state.json`, y qué hace cada componente.
3. **Política y contrato:** `resolved`, `needs_review` y `error`; validación en `consultas.py`.
4. **Decisiones:** envío secuencial, un intento por ejecución, guardado tras cada consulta.
5. **Demostración** (ver abajo).
6. **Pruebas:**
   - 12/12 contratos válidos.
   - consulta_011 fallaba y se corrigió con el ajuste del prompt de Mariana.
   - 17/17 pruebas técnicas OK.
7. **Limitaciones:** validar la forma no garantiza la verdad; cuota de Gemini; categorías `horarios`/`calendario`.

## Demostración

Preparación:

```powershell
docker compose up -d --wait
Rename-Item data\state.json state_previo.json -ErrorAction SilentlyContinue
```

**1. Consulta resuelta.** Ejecutar `python processor.py` y mostrar `consulta_004` en `data/state.json`: `resolved`, "Programación Inicial es gratuito", fuente `cursos`.

**2. Consulta derivada.** En el mismo archivo, mostrar `consulta_010` (cuotas) o `consulta_011` (cursos presenciales en enero): `needs_review` con su motivo.

**3. Fallo técnico y recuperación:**

```powershell
docker compose stop
New-Item inbox\consulta_demo.txt -Value "¿Cuándo comienza Herramientas Digitales?" -Force
python processor.py              # [ERROR] consulta_demo: No se pudo leer la respuesta del Webhook...
docker compose up -d --wait
python processor.py              # [OK] consulta_demo: resolved; el resto [SKIP]
Remove-Item inbox\consulta_demo.txt
```

Al terminar: `Move-Item data\state_previo.json data\state.json -Force`.
