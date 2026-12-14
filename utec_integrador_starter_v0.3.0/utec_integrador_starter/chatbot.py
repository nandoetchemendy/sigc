"""Chatbot por consola (NO forma parte del flujo oficial).

Permite hacer preguntas una por una al workflow de n8n sin crear archivos en inbox/.
Cada pregunta recibe un id propio (chat_001, chat_002, ...) y se valida contra el
mismo contrato que el flujo oficial, reutilizando processor.procesarConsulta.

Las conversaciones se guardan en data/chatbot.json, separadas de data/state.json
para no mezclarlas con las consultas del inbox (RNF-03).

Uso:
    python chatbot.py
    Escribí "salir" (o presioná Ctrl+C) para terminar.
"""

import sys
import time

import processor

STATE_CHATBOT = "data/chatbot.json"
COMANDOS_SALIR = ("salir", "exit", "q")


def siguienteId(historial: dict) -> str:
    """Devuelve el próximo id libre (chat_001, chat_002, ...) según lo ya guardado."""
    return f"chat_{len(historial) + 1:03d}"


def mostrarRespuesta(resultado: dict, segundos: float | None) -> None:
    """Muestra al usuario la respuesta, el motivo de derivación o el error técnico."""
    tiempo = f" ({segundos:.2f} s)" if segundos is not None else ""
    status = resultado["status"]
    if status == "resolved":
        print(f"\nBot{tiempo}: {resultado['answer']}")
        print(f"     Fuentes: {', '.join(resultado['sources'])}")
    elif status == "needs_review":
        print(f"\nBot{tiempo}: Tu consulta fue derivada a una persona del equipo.")
        print(f"     Motivo: {resultado['reason']}")
    else:
        print(f"\nBot{tiempo}: No pude procesar tu consulta por un problema técnico.")
        print(f"     Detalle: {resultado['reason']}")


def ejecutarChatbot(config: dict) -> None:
    """Bucle principal: pide una consulta, la envía a n8n, muestra el resultado y repite."""
    state_file = processor.BASE_DIR / config.get("chatbot_state_file", STATE_CHATBOT)
    try:
        historial = processor.cargarEstado(state_file)
    except ValueError as exc:
        sys.exit(f"ERROR: {exc}")

    print("=========== Chatbot Centro Horizonte ===========")
    print('Escribí tu consulta. Para terminar escribí "salir".')

    while True:
        try:
            consulta = input("\nVos: ").strip()
        except (KeyboardInterrupt, EOFError):  # Ctrl+C o fin de la entrada
            print()
            break

        if consulta.lower() in COMANDOS_SALIR:
            break
        if not consulta:
            print("Ingresá una consulta válida.")
            continue  # vuelve a pedir la consulta sin llamar a n8n

        id_consulta = siguienteId(historial)
        inicio = time.perf_counter()
        resultado = processor.procesarConsulta(id_consulta, consulta, config["webhook_url"])
        segundos = time.perf_counter() - inicio
        mostrarRespuesta(resultado, segundos)

        # Se guarda la pregunta junto al resultado para poder revisar la conversación después
        historial[id_consulta] = {"question": consulta, **resultado}
        processor.guardarEstado(state_file, historial)

    print(f"¡Hasta luego! Conversación guardada en {state_file.relative_to(processor.BASE_DIR)}")


if __name__ == "__main__":
    ejecutarChatbot(processor.getConfig())
