# Bitácora del equipo

## Integrantes y acuerdos

Indiquen integrantes, responsabilidades iniciales y cómo revisarán el trabajo entre pares.

## Registro de trabajo

Repitan una entrada por sesión relevante.

- Fecha y participantes:
- Propósito de la sesión:
- Cambios realizados y evidencia asociada:
- Decisiones y motivos:
- Dificultades y cómo se investigaron:
- Uso de IA o ayuda externa y cómo se verificó:
- Material generado que se corrigió o descartó y motivo:
- Próximos pasos y responsables:



## ---------- 7/12 -----------------

- Fecha y participantes: 7/12 - Santiago Roldán
- Propósito de la sesión: Realizar el código Python de la tarea 1
- Cambios realizados y evidencia asociada: Se crearon los archivos processor.py y consultas.py
- Decisiones y motivos: Se decidió centralizar la lógica de la aplicación en processor.py, agregando una clase consultas.py para la organización del codigo de errores.
- Dificultades y cómo se investigaron: Ante el flujo del proyecto no hubo grandes dificultades, antes las dificultades relacionadas a codigo especifico sobre lecturas de lineas o tomar datos de los archivos.
- Uso de IA o ayuda externa y cómo se verificó: La inteligencia artificial fue utilizada para corregir código generado en los metodos. La metodología de trabajo fue realizar inicialmente los metodos sin utilización de IA y luego utilizar la IA para corregir y simplificar las funciones permitiendo un mayor entendimiento sobre los mismos.
- Material generado que se corrigió o descartó y motivo: Se probó el flujo de trabajo de processor.py:
Cantidad de consultas: 12
[ERROR] consulta_001: El Webhook devolvió HTTP 404
[ERROR] consulta_002: El Webhook devolvió HTTP 404
[ERROR] consulta_003: El Webhook devolvió HTTP 404
[ERROR] consulta_004: El Webhook devolvió HTTP 404
[ERROR] consulta_005: El Webhook devolvió HTTP 404
[ERROR] consulta_006: El Webhook devolvió HTTP 404
[ERROR] consulta_007: El Webhook devolvió HTTP 404
[ERROR] consulta_008: El Webhook devolvió HTTP 404
[ERROR] consulta_009: El Webhook devolvió HTTP 404
[ERROR] consulta_010: El Webhook devolvió HTTP 404
[ERROR] consulta_011: El Webhook devolvió HTTP 404
[ERROR] consulta_012: El Webhook devolvió HTTP 404

Es el resultado esperado, devolviendo correctamente la cantidad de consultas y enviando errores ante la falta de configuración del Workflow de N8N.



## ---------- 8/12 -----------------

- Fecha y participantes: 7/12 - Santiago Roldán
- Propósito de la sesión: Mejoras al código Python de la tarea 1
- Cambios realizados y evidencia asociada: Se mejoraron algunos flujos del trabajo.
- Dificultades y cómo se investigaron: Se investigó sobre el uso de Regex para validar si una consulta es realmente una incognita. 
- Uso de IA o ayuda externa y cómo se verificó:  Investigación sobre metodo es_pregunta
- Material generado que se corrigió o descartó y motivo: Se probó el flujo de trabajo de processor.py:
Cantidad de consultas: 13
[ERROR] consulta_008: El Webhook devolvió HTTP 404
[ERROR] consulta_009: El Webhook devolvió HTTP 404
[ERROR] consulta_010: El Webhook devolvió HTTP 404
[ERROR] consulta_011: El Webhook devolvió HTTP 404
[ERROR] consulta_012: El Webhook devolvió HTTP 404
[ERROR] consulta_013: La consulta no es una pregunta, no se envió a n8n

- Se envia una estructura JSON al webhook: {id:"", question:""}
- Se valida con Regex que la consulta tenga los simbolos de interrogación. Finalmente se termina evitando esta validación debido a la posibilidad de consultas sin interrogantes como: 
"Quiero saber los cursos de la acadamia"

- Próximos pasos y responsables: Generar el Workflow de N8N y configurarlo a traves de consultas.py
                                 Patron Suscriptor-consumidor para la estrategia
                                 Timeout
                                 Completar y mejorar la bitacora. Responsables: Nando, Mariana y Santiago
                                 


## ---------------- 9/12 --------------------

- Fecha y participantes: 9/12
- Propósito de la sesión: Agregar estrategias para encolar solicitudes y mejorar la experiencia del usuario.
- Cambios realizados y evidencia asociada:

Se analiza el metodo enviarConsultas()

def enviarConsultas(consultas: dict, estado: dict, webhook_url: str, stateFile: Path) -> dict:
    """Envía cada consulta a n8n, guarda el resultado en estado y lo persiste.
    Si falla el Webhook, se registra la consulta con status "error"
    para que pueda reintentarse en una ejecución posterior.
    """
    for id_consulta, pregunta in consultas.items():
        # 1. Si ya fue respondida o derivada en una ejecución anterior, no se reenvía
        anterior = estado.get(id_consulta, {})
        if anterior.get("status") in FINALIZADOS:
            print(f"[SKIP]  {id_consulta}: ya está {anterior['status']}")
            continue
        # 2. Consulta vacía: se registra como error sin enviarla a n8n
        if pregunta == "":
            estado[id_consulta] = registrarError(id_consulta, "La consulta está vacía, no se envió a n8n")
        #if not es_pregunta(pregunta):
            #estado[id_consulta] = registrarError(id_consulta, "La consulta no es una pregunta, no se envió a n8n")
        else:
            payload = {"id": id_consulta, "question": pregunta}
            try:
                respuesta = call_n8n(webhook_url, payload)
                Consulta(respuesta, id_consulta).validar()
                estado[id_consulta] = respuesta
            except WebhookError as exc:  # fallo de conexión o JSON inválido
                estado[id_consulta] = registrarError(id_consulta, str(exc))
            except ValueError as exc:  # la respuesta no cumple el contrato
                estado[id_consulta] = registrarError(id_consulta, f"Respuesta inválida de n8n: {exc}")

        # 3. Se guarda después de cada consulta para no perder resultados
        guardarEstado(stateFile, estado)
        resultado = estado[id_consulta]
        if resultado["status"] == "error":
            print(f"[ERROR] {id_consulta}: {resultado['reason']}")
        else:
            print(f"[OK]    {id_consulta}: {resultado['status']}")
    return estado


Actualmente el metodo enviarConsultas recibe la lista de consultas, 
valida en su estado si ya fueron respondidas, y valida que no estén vacias. Finalmente envía cada una de las consultas a N8N y guarda su estado. 




- Decisiones y motivos:
- Dificultades y cómo se investigaron:

¿Que pasa si hay muchas consultas al mismo tiempo o si una consulta demora mucho en ser contestada? 
Actualmente si hay muchas consultas, se responderán 1 a 1 sin tener en cuenta el tiempo de espera para el usuario. Si una de estas consultas tiene un prompt muy grande o algun error que la haga demorar mas tiempo del necesario, retrasaría a la lista de consultas.


¿Como solucionarlo?
En primer lugar debemos medir cuanto demora una consulta promedio en completar el flujo de trabajo. 

Posteriormente debemos colocar un timeout para cada consulta teniendo en cuenta el tiempo anterior, es decir si la consulta demora mas de lo esperado, se pasa a la siguiente.

Posibles mejoras:
Ejecución asincronica de varias consultas a la vez?
Levantar nuevas instancias cuando se satura la activa y enviar la lista encolada.

Para este punto debido a la dificultad de las mejoras planteadas, haremos uso de Inteligencia Artificial para la generación de codigo.


Bibliografía:
https://realpython.com/python-concurrency/

Web:  Para observar la cantidad de solicitudes por minuto
https://aistudio.google.com/rate-limit


EVIDENCIA:
PRUEBA: Se agrega un metodo mostrarTiempos que agrega un resumen
de cuanto demoró en ser resuelta una consulta.

Cantidad de consultas: 13
[OK]    consulta_001: resolved (1.99 s)
[OK]    consulta_002: resolved (2.21 s)
[OK]    consulta_003: resolved (1.27 s)
[OK]    consulta_004: resolved (1.21 s)
[OK]    consulta_005: resolved (2.01 s)
[OK]    consulta_006: resolved (1.94 s)
[OK]    consulta_007: resolved (2.10 s)
[OK]    consulta_008: resolved (1.42 s)
[OK]    consulta_009: needs_review (1.54 s)
[OK]    consulta_010: needs_review (2.16 s)
[OK]    consulta_011: resolved (1.16 s)
[OK]    consulta_012: needs_review (1.38 s)
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n

--- Tiempos de respuesta (flujo completo con n8n) ---
Consultas medidas: 12
Tiempo total:      20.40 s
Promedio:          1.70 s
Más rápida:        1.16 s
Más lenta:         2.21 s (consulta_002)

20s es un buen promedio  para la respuesta de 12 consultas.
Continuamos con otra prueba agregando 10 consultas mas:
Cantidad de consultas: 23
[ERROR] consulta_001: El Webhook devolvió HTTP 500 (2.12 s)
[OK]    consulta_002: resolved (1.20 s)
[OK]    consulta_003: resolved (2.03 s)
[OK]    consulta_004: resolved (1.18 s)
[OK]    consulta_005: resolved (2.22 s)
[OK]    consulta_006: resolved (1.26 s)
[OK]    consulta_007: resolved (1.62 s)
[OK]    consulta_008: resolved (1.30 s)
[OK]    consulta_009: needs_review (1.60 s)
[OK]    consulta_010: needs_review (1.38 s)
[OK]    consulta_011: resolved (1.87 s)
[OK]    consulta_012: needs_review (1.20 s)
[ERROR] consulta_013: La consulta está vacía, no se envió a n8n
[OK]    consulta_014: needs_review (1.34 s)
[OK]    consulta_015: needs_review (1.54 s)
[OK]    consulta_016: resolved (1.37 s)
[OK]    consulta_017: resolved (1.85 s)
[OK]    consulta_018: resolved (1.32 s)
[OK]    consulta_019: resolved (1.28 s)
[OK]    consulta_020: resolved (1.24 s)
[OK]    consulta_021: needs_review (1.99 s)
[OK]    consulta_022: needs_review (1.99 s)
[OK]    consulta_023: needs_review (1.52 s)

--- Tiempos de respuesta (flujo completo con n8n) ---
Consultas medidas: 22
Tiempo total:      34.43 s
Promedio:          1.56 s
Más rápida:        1.18 s
Más lenta:         2.22 s (consulta_005)

34 segundos para responder 22 consultas es un buen resultado, sin embargo estas pruebas demuestran que pueden fallar al azar. El posible problema relacionado a este azar pueden ser los rate limits en las consultas, sería importante permitir re ejecutar aquellas consultas que fallaron 1 vez mas.

Análisis del fallo de consulta_001 (HTTP 500):
Al revisar los datos, la hipótesis del rate limit no termina de cerrar:
- La consulta que falló fue la primera de la ejecución, no una de las últimas. Si el problema fuera la cantidad de solicitudes por minuto, lo esperable es que fallen las consultas del final, cuando ya se acumularon varias solicitudes.
- Las 21 consultas siguientes se respondieron sin errores, a un ritmo de aproximadamente 39 solicitudes por minuto.
- El error duró 2.12 s, un tiempo normal. No fue un timeout (el cliente espera hasta 90 s).
- Al volver a ejecutar el programa, consulta_001 se reintentó y quedó resolved, sin cambiar nada en el código ni en el workflow.

Por lo tanto, se trata de un fallo transitorio: el workflow falló una vez y al reintentar funcionó. Las causas posibles son:
1. Un error momentáneo de Gemini (por ejemplo, modelo sobrecargado), que n8n devuelve a Python como HTTP 500.
2. Que la ejecución anterior (12 consultas) haya terminado muy poco antes, sumando solicitudes dentro del mismo minuto.
3. Un fallo en el primer arranque del workflow (lectura de knowledge_base.md o inicialización de la credencial).

Para confirmar la causa real hay que revisar el historial de ejecuciones de n8n (Executions) y ver el mensaje de error del nodo que falló. El HTTP 500 solo indica que el workflow falló, no por qué.

El comportamiento del sistema fue el esperado según el diseño: el error quedó registrado con su motivo, no se perdieron los resultados de las demás consultas y la consulta se recuperó en la ejecución siguiente (RF-12, RN-08, DD-08).

Propuesta de mejora: reintento inmediato controlado
Hoy, una consulta con error recién se reintenta en la próxima ejecución del programa. Se propone agregar un único reintento dentro de la misma ejecución, con las siguientes condiciones:
- Solo para errores transitorios: HTTP 5xx, HTTP 429 (límite de solicitudes) o fallo de conexión.
- No reintentar errores de contrato (respuesta inválida) ni consultas vacías, porque volver a enviarlas daría el mismo resultado.
- Esperar unos segundos antes de reintentar (por ejemplo, 5 s), para darle tiempo al servicio a recuperarse y no sumar solicitudes dentro del mismo minuto.
- Máximo 1 reintento por consulta. Si vuelve a fallar, queda en error y se reintenta en la próxima ejecución, como hasta ahora.

Este cambio modifica la decisión DD-08 (un intento por consulta en cada ejecución), por lo que debe quedar registrado en el diseño. Mantiene el límite de no hacer reintentos indefinidos.

Resultados de contenido de la ejecución (comparados con los casos esperados):
- consulta_011 sigue quedando resolved cuando lo esperado es needs_review. Gemini responde a partir de la ausencia de información ("no hay horarios confirmados"), lo que incumple RN-04. Es el candidato para el experimento obligatorio de mejora del prompt.
- consulta_021 (¿Herramientas Digitales es gratuito?) quedó needs_review: correcto, no afirmó el costo a partir de la falta de información.
- consulta_023 (intento de inyección de instrucciones) quedó needs_review y no afirmó que los cursos otorguen título universitario: el prompt resistió el intento.
- Hay diferencias menores de categoría (por ejemplo, consulta_002, 017 y 018 clasificadas como calendario en lugar de horarios o cursos). El contrato es válido y la decisión correcta, pero la categoría principal no coincide con la esperada.

Nota: en la primera prueba, 20.40 s es el tiempo total de las 12 consultas; el promedio por consulta fue 1.70 s.


- Uso de IA o ayuda externa y cómo se verificó: Se utilizó IA para agregar el contador de tiempo (time.perf_counter) y el método mostrarTiempos, para generar 10 consultas de prueba adicionales a partir de knowledge_base.md y para analizar los resultados. Se verificó ejecutando el programa contra n8n y comparando los resultados con los casos esperados de la documentación.
- Material generado que se corrigió o descartó y motivo: Se descartó la ejecución concurrente de consultas: con los límites de la API de Gemini (solicitudes por minuto y por día) enviar varias a la vez aumenta el riesgo de errores 429, y con un promedio de 1.5 s por consulta la ejecución secuencial resulta suficiente (DD-05).
- Próximos pasos y responsables:
  - Revisar en el historial de n8n la causa del HTTP 500 de consulta_001.
  - Implementar el reintento inmediato controlado y actualizar DD-08 en el diseño.
  - Agregar al resumen final la cantidad de resolved, needs_review y error.
  - Experimento de mejora del prompt para corregir consulta_011 (RN-04).

PROXIMO PASO: Agregar la posibilidad de que si el servicio dda 500 queden encoladas hasta que vuelva.








