"""Menú de ejecución para desarrollo y pruebas 
(NO forma parte del flujo oficial).
El flujo oficial se ejecuta directamente con:  python processor.py
Este menú solo agrupa ese flujo y las pruebas de estrés de estres.py.

Uso:
    python menu.py
"""

import estres
import processor
import chatbot
HILOS_PARALELO = 2


def menu() -> None:
    config = processor.getConfig()
    print("=========== SIGC - Procesador de consultas ===========")
    print("1) Flujo oficial                 (inbox/     -> data/state.json)")
    print("2) Prueba de estrés, secuencial  (inbox-pro/ -> data/state_pro.json)")
    print(f"3) Prueba de estrés, {HILOS_PARALELO} hilos     (inbox-pro/ -> data/state_pro.json)")
    print("4) Chatbot ;)                   (preguntas por consola -> data/chatbot.json)")
    print("0) Salir")
    opcion = input("Elegí una opción: ").strip()

    if opcion == "1":
        processor.ejecutar(config)
    elif opcion in ("2", "3"):
        respuesta = input("¿Empezar desde cero? Borra solo data/state_pro.json (s/N): ").strip().lower()
        hilos = 1 if opcion == "2" else HILOS_PARALELO
        estres.ejecutarEstres(config, hilos, reiniciar=respuesta == "s")
    elif opcion == "4":  # input() devuelve texto, por eso se compara con "4" y no con 4
        chatbot.ejecutarChatbot(config)


if __name__ == "__main__":
    menu()
