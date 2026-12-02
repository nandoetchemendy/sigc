# Proyecto Final Certificado de desarrollo



## Introducción y contexto
El Centro Horizonte es una institución educativa ficticia que recibe consultas sobre cursos, inscripciones, horarios y constancias. Su equipo administrativo debe revisar información institucional y decidir cuándo puede responder y cuándo necesita intervenir una persona.

Construyan un prototipo que lea consultas desde archivos de texto, las envíe a un workflow de n8n y utilice Gemini para clasificarlas, responder con evidencia o derivarlas a revisión humana. Python conservará el estado de las consultas entre ejecuciones.

La documentación es sintética. El prototipo genera resultados locales para revisar; no envía correos ni responde a personas reales. El desafío incluye reconocer los límites del modelo, detectar respuestas incorrectas y justificar las mejoras del equipo.

Este proyecto de integración está pensado para estudiantes que ya trabajaron con funciones, diccionarios, archivos, JSON y excepciones en Python, y conocen Docker, webhooks, n8n y LLM a nivel introductorio. Trabajarán en equipos de hasta tres, con autonomía moderada: el starter prepara la infraestructura y el equipo diseña, implementa, prueba y justifica la solución.

Esta descripción y las tareas de la intranet constituyen la consigna oficial del proyecto 4263. La especificación técnica enlazada completa los requisitos de implementación; el repositorio también contiene las herramientas y la guía de inicio. Los criterios de evaluación públicos están disponibles desde el comienzo. Material v0.3.0, preparado para revisión académica.

## Objetivos de aprendizaje
Al finalizar podrán:

Analizar un problema, delimitar requisitos y justificar decisiones de diseño.
Procesar archivos y persistir un diccionario de estados mediante Python y JSON.
Construir un workflow que lea documentación local e integre Gemini.
Evaluar clasificación, fundamentación y derivación sin confundir ausencia de información con una respuesta completa.
Integrar componentes por HTTP y diagnosticar fallos.
Diseñar pruebas, conservar evidencia y evaluar cambios.
Documentar responsabilidades, decisiones y uso de IA, y defender el trabajo del equipo.
Recursos
Material del proyecto
Repositorio del starter: contiene el paquete ZIP del proyecto.

### Dentro de la carpeta extraída encontrarán:

README.md: recorrido de inicio y mapa de archivos.
guia_de_inicio.md: preparación y verificación del entorno local.
especificacion_tecnica.md: contrato JSON y política de estados, para consultar durante el diseño, la implementación y las pruebas.
criterios_evaluacion.md: rúbrica pública de 100 puntos y evidencias a presentar.
Documentación a todos los recursos en español del curso
Recursos
Documentación técnica en inglés
Archivos y JSON en Python: lectura, escritura y serialización del estado.
Excepciones en Python: tratamiento de fallos sin perder resultados previos.
Docker Compose: arranque y administración del entorno local.
Lectura de archivos en n8n y extracción de texto: acceso al Markdown montado.
Webhook y Respond to Webhook: contrato de entrada y respuesta.
Google Gemini en n8n: configuración del nodo y de su credencial.
Consulta opcional
Límites de Gemini: consulta de la cuota activa y planificación de pruebas.
Requisitos generales
Entorno y organización
Cada grupo trabajará con su entorno Docker local y una instancia de n8n sin workflows proporcionados. Utilicen el Compose del starter, con n8n 2.46.5 y la documentación montada en modo de solo lectura. El procesador Python 3.11 o posterior se ejecuta en el equipo local, fuera del contenedor. Pueden trabajar en Windows con PowerShell, Linux, macOS o WSL; la guía distingue los comandos de cada terminal. Se requiere conexión a Internet para descargar las herramientas y usar Gemini API, una cuenta de Google con acceso a su capa gratuita y un equipo capaz de ejecutar Docker.

### El modelo previsto es gemini-3.5-flash-lite. Si no está disponible en su capa gratuita, consulten al mentor antes de sustituirlo. Cada estudiante tendrá su clave; pueden configurar credenciales individuales dentro de la instancia del grupo. La guía explica cómo configurar el acceso.

## Pueden elegir el repositorio y el nombre de su carpeta principal. La entrega debe incluir:

README.md
processor.py
http_client.py
compose.yaml
config.example.json
workflow.json
knowledge/knowledge_base.md
inbox/consulta_*.txt
docs/diseno.md
docs/bitacora.md
docs/pruebas.md
presentacion/README.md
Pueden agregar módulos propios. presentacion/README.md debe contener la presentación o un enlace accesible y las instrucciones para la demostración. data/state.json es un archivo de ejecución local: no se exige publicarlo en el repositorio; incluyan resultados sintéticos seleccionados en el registro de pruebas.

El README.md inicial del starter debe evolucionar hasta documentar la solución del equipo: integrantes, funcionamiento, configuración, ejecución, reproducción de pruebas y limitaciones, con enlaces al diseño, la bitácora, las pruebas y la presentación. La guía común de instalación puede seguir enlazada.

La evaluación es manual, con defensa oral y una única nota de equipo sobre 100 puntos. Las tareas aportan evidencia a la misma rúbrica; no suman una segunda distribución de puntajes. La tarea «Consolidar la entrega y defender decisiones» indica el canal, las fechas y la autoevaluación final.

## Código y alcance
Usen la biblioteca estándar de Python; el starter proporciona únicamente call_n8n para el transporte HTTP.
Desarrollen su propio procesador de archivos, persistencia, validación del resultado y gestión de errores. No se entrega una solución Python ni un workflow resuelto.
Organicen el código en funciones, con nombres descriptivos, UTF-8 y documentación de las decisiones relevantes. No se exige un linter adicional.
El procesamiento se inicia al ejecutar el programa; no se exige vigilar permanentemente la carpeta.
La base es un único Markdown con cinco secciones. n8n debe leerlo y enviar el documento completo a Gemini en cada consulta. No se requiere un parser de Markdown.
No se requieren interfaz gráfica, Gmail, Google Sheets, bases de datos externas, RAG, embeddings, agentes múltiples ni despliegue público.
El uso de IA para desarrollar está permitido y debe registrarse. Todo integrante debe poder explicar los artefactos utilizados o generados.
Registren también cómo verificaron, corrigieron o descartaron lo generado con IA. Las decisiones y los resultados deben poder contrastarse con evidencia.
Utilicen solamente datos sintéticos y servicios gratuitos. No incluyan claves, credenciales exportadas ni copias del volumen n8n en la entrega.
Los formatos de intercambio y la política de estados están en la especificación técnica obligatoria enlazada en Recursos.

# TAREAS 

0. Analizar el problema y diseñar la solución
Antes de implementar, definan cómo colaborarán Python, n8n y Gemini para procesar las consultas del Centro Horizonte.

Instrucciones:

Lean la documentación institucional en knowledge/knowledge_base.md y las consultas de la carpeta inbox/.
Identifiquen qué responsabilidad tendrá cada componente: Python, n8n y Gemini.
Representen el recorrido de una consulta, desde la lectura del archivo hasta el almacenamiento de su resultado, mediante un diagrama sencillo o una explicación escrita.
Expliquen cómo aplicarán la política de estados del proyecto ante:
Una consulta que puede responderse con la documentación.
Una consulta ambigua o sin información suficiente.
Una consulta con varias preguntas, de las cuales solo algunas pueden responderse.
Un fallo técnico durante el procesamiento.
Distribuyan las responsabilidades del equipo y registren los acuerdos iniciales en la bitácora.
Resultado esperado:

Un diseño que describa el recorrido de los datos, las responsabilidades de cada componente y el tratamiento de los casos anteriores. El diseño podrá actualizarse durante el desarrollo para reflejar las decisiones del equipo.

Archivos:

docs/diseno.md: diseño de la solución.
docs/bitacora.md: integrantes, distribución inicial del trabajo y acuerdos del equipo.



1. Preparar y verificar el entorno
Preparen el entorno local que utilizarán para desarrollar y probar la solución.

Instrucciones:

Sigan la guía de inicio incluida en el starter.
Verifiquen que Python y Docker Compose estén disponibles y cumplan los requisitos del proyecto.
Inicien los servicios con el archivo compose.yaml proporcionado y creen la cuenta local de n8n.
Configuren una credencial de Gemini en n8n para utilizarla en el workflow del equipo.
Comprueben que la documentación institucional esté disponible dentro del contenedor en /files/knowledge/knowledge_base.md.
Si encuentran problemas de configuración, registren en la bitácora el problema y cómo lo resolvieron.
Resultado esperado:

Un entorno con n8n accesible, la credencial de Gemini configurada y la documentación institucional disponible, preparado para construir el workflow.

Archivos:

docs/bitacora.md: problemas relevantes de configuración y sus soluciones, si los hubo.



2. Implementar el procesador Python
Desarrollen el programa que leerá las consultas, las enviará a n8n y conservará sus resultados entre ejecuciones.

Instrucciones:

Creen processor.py como punto de entrada y documenten en el README.md cómo ejecutarlo.
Lean la configuración y los archivos .txt de inbox/. Utilicen el nombre del archivo sin extensión como identificador de cada consulta.
Envíen las consultas mediante la función call_n8n proporcionada en http_client.py.
Validen la estructura de las respuestas según el contrato JSON del proyecto: campos obligatorios, tipos, valores permitidos, coincidencia del identificador y coherencia entre status, answer, reason y sources.
Mantengan un diccionario de estados indexado por identificador y guárdenlo como JSON:
Si existe un archivo de estado, carguen su contenido.
Si todavía no existe, comiencen con un diccionario vacío.
Las consultas con estado resolved o needs_review no deben volver a enviarse.
Las consultas con estado error deben poder reintentarse en una ejecución posterior.
Contemplen los siguientes casos:
Inbox vacío: el programa finaliza sin enviar solicitudes.
Consulta vacía: registren un error sin enviarla a n8n.
Fallo de conexión o respuesta inválida: registren un error con un motivo comprensible y conserven los resultados anteriores.
Archivo de estado corrupto: informen el problema y preserven el archivo, sin sobrescribirlo silenciosamente.
Resultado esperado:

El programa procesa las consultas pendientes y persiste sus resultados. Al ejecutarlo nuevamente con el mismo inbox, omite las consultas finalizadas y permite reintentar las que quedaron en error, sin realizar reintentos indefinidos.

La validación de Python comprueba el contrato de respuesta. La fundamentación de las respuestas de Gemini se revisará durante las pruebas del equipo.

Archivos:

processor.py: programa principal.
config.example.json: configuración de ejemplo, sin secretos.
README.md: instrucciones de ejecución.
Módulos adicionales, si el equipo los necesita.



3. Construir el workflow de consultas
Construyan un workflow de n8n que utilice la documentación institucional y Gemini para clasificar una consulta y responderla o derivarla a revisión humana.

Instrucciones:

Creen el workflow desde cero para recibir mediante un Webhook una solicitud como esta:
  {
    "id": "consulta_001",
    "question": "¿Cómo puedo contactar al área administrativa?"
  }
Lean /files/knowledge/knowledge_base.md, extraigan su texto e incorporen el documento completo al contexto enviado a Gemini.
Diseñen el prompt para aplicar la política de respuesta y devolver el contrato JSON definido a continuación.
Devuelvan el resultado mediante la respuesta al Webhook.
Prueben una consulta antes de conectar todo el inbox.
Publiquen el workflow y utilicen su URL de producción para conectarlo con Python.
Contrato de respuesta:

Campo	Requisito
id	Cadena idéntica al identificador recibido.
category	Una de: institucion, cursos, inscripciones, horarios, calendario, certificaciones o fuera_de_alcance.
status	resolved o needs_review.
answer	Texto no vacío si el estado es resolved; null si es needs_review.
reason	null si el estado es resolved; explicación no vacía si es needs_review.
sources	Lista de identificadores de secciones utilizadas, sin duplicados.
Las fuentes válidas son institucion, cursos, inscripciones, calendario y certificaciones. Las categorías clasifican el tema; las fuentes identifican las secciones consultadas.

Una respuesta resolved debe incluir al menos una fuente que respalde sus afirmaciones. Para needs_review, incluyan las fuentes que justifiquen la derivación; la lista puede estar vacía cuando la consulta esté fuera del alcance de la documentación.

Política de respuesta:

Usen resolved cuando todas las partes de la consulta puedan responderse con información explícita de la documentación y no requieran intervención humana.
Usen needs_review cuando falte información, la consulta sea ambigua, esté fuera de alcance o requiera una gestión humana.
Si la consulta contiene varias preguntas y alguna requiere revisión, deriven la consulta completa y expliquen el motivo en reason.
Una negación explícita de la documentación puede fundamentar una respuesta. La ausencia de información no permite afirmar que algo no existe o no estará disponible.
Si hay varios temas, elijan la categoría principal.
Resultado esperado:

El workflow lee la documentación y devuelve un JSON que respeta el contrato, con una respuesta fundamentada o un motivo de derivación comprensible. Las respuestas deben surgir de la documentación y no inventar datos.

El prompt debe quedar incluido en el workflow. Expliquen sus principales decisiones en docs/diseno.md.

Archivos:

workflow.json: workflow exportado, incluido el prompt.
docs/diseno.md: decisiones sobre el workflow y el prompt.



4. Integrar y ejecutar el sistema
Conecten el procesador Python con el workflow de n8n y comprueben el recorrido completo de una consulta.

Instrucciones:

Configuren el procesador para utilizar la URL de producción del workflow publicado.
Ejecuten el programa con las doce consultas proporcionadas en el starter.
Comprueben que las solicitudes llegan a n8n, que Python recibe las respuestas y que los resultados quedan guardados en el archivo de estado.
Ejecuten nuevamente el programa con el mismo inbox:
Las consultas con estado resolved o needs_review no deben generar nuevas solicitudes.
Las consultas con estado error deben volver a intentarse.
Agreguen una consulta con un identificador nuevo y comprueben que se procesa sin repetir las consultas finalizadas.
Registren los resultados y los problemas detectados en docs/pruebas.md.
La consulta nueva puede formar parte de los casos adicionales de la tarea Probar y mejorar la solución. Los resultados de esta integración servirán como línea de base para comparar los cambios posteriores.

Resultado esperado:

El sistema completa el recorrido archivo de consulta → Python → n8n → Gemini → Python → estado guardado. Los resultados persisten entre ejecuciones y las consultas finalizadas no se reprocesan.

Archivos:

docs/pruebas.md: resultados de la integración y comprobación de persistencia.
README.md: instrucciones para conectar y ejecutar el sistema completo.



5. Probar y mejorar la solución
Evalúen el comportamiento del sistema y utilicen los resultados para justificar una modificación y comprobar su efecto.

Instrucciones:

Completen el registro de las doce consultas proporcionadas y agreguen al menos tres casos propios. Pueden reutilizar la consulta adicional de la tarea de integración.
Elijan situaciones diferentes, como consultas ambiguas, con varias preguntas, sin información suficiente o fuera de alcance.
Definan el resultado esperado antes de ejecutar cada caso nuevo y contrasten las respuestas con la documentación institucional.
Incluyan comprobaciones de:
Consulta vacía.
Persistencia entre ejecuciones.
Respuesta que incumple el contrato JSON.
Archivo de estado corrupto.
Fallo de conexión con n8n.
Pueden reutilizar las comprobaciones ya documentadas durante el desarrollo y la integración. Para las pruebas que alteren archivos de estado, trabajen sobre una copia.

Revisión de los resultados:

Distingan entre cumplimiento del contrato JSON y calidad del contenido. Comprueben si la respuesta está respaldada por la documentación, si las fuentes son pertinentes y si corresponde responder o derivar.

Para cada caso, registren en docs/pruebas.md:

La consulta o condición probada.
El resultado esperado.
El resultado obtenido.
La conclusión y los problemas detectados.
Modificación y comparación:

Realicen al menos una modificación justificada en el código, el workflow o el prompt a partir de los problemas observados.
Ejecuten nuevamente las doce consultas proporcionadas y comparen los resultados con la línea de base.
Expliquen si conservaron o descartaron la modificación y por qué. La modificación puede no mejorar el resultado: lo importante es evaluarla con evidencia.
Conserven en el registro los casos fallidos y sus resultados.
Resultado esperado:

Un registro que permita identificar qué funciona, qué falla y qué efecto tuvo la modificación, con conclusiones respaldadas por las pruebas.

Archivos:

docs/pruebas.md: casos, resultados y comparación antes/después.



6. Consolidar la entrega y defender decisiones
Organicen la entrega para que otra persona pueda reproducir la solución y preparen una demostración del trabajo realizado.

Instrucciones:

Actualicen el README.md con:
Integrantes del equipo.
Descripción del funcionamiento.
Configuración y comandos de ejecución.
Instrucciones para reproducir las pruebas.
Limitaciones conocidas.
Enlaces al diseño, la bitácora, las pruebas y la presentación.
Exporten el workflow como workflow.json y revisen que la entrega no contenga secretos ni datos reales.
Comprueben que las instrucciones permitan ejecutar la solución desde una copia limpia del repositorio.
Verifiquen que la bitácora incluya las contribuciones de cada integrante, las decisiones y el uso de IA.
Preparen una presentación que explique el problema, la solución, las decisiones principales y los resultados de las pruebas.
Archivos de la entrega:

README.md
processor.py
http_client.py
compose.yaml
config.example.json
workflow.json
knowledge/knowledge_base.md
inbox/consulta_*.txt
docs/diseno.md
docs/bitacora.md
docs/pruebas.md
presentacion/README.md
Pueden incluir módulos adicionales. El archivo presentacion/README.md debe contener la presentación o un enlace accesible, junto con las instrucciones para la demostración.

El archivo de estado es de ejecución local: no es necesario publicarlo. Incluyan los resultados relevantes en el registro de pruebas.

Defensa:

Todos los integrantes deben participar y poder explicar el código, el workflow, el uso de Gemini y las decisiones del equipo.

Durante la demostración, muestren:

Una consulta resuelta con información respaldada.
Una consulta derivada a revisión humana.
Un fallo técnico y su recuperación.
Entrega:

Entreguen el enlace al repositorio y demás documentación que deseen adjuntar antes de la fecha limite.

Resultado esperado:

Una entrega reproducible y una defensa en la que el equipo demuestre comprensión de la solución, explique sus limitaciones y respalde sus conclusiones con las pruebas realizadas.
