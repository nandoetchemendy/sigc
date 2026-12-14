"""Pruebas de estrés del procesador (NO forma parte del flujo oficial).

Envía las consultas de inbox-pro/ y guarda los resultados en data/state_pro.json,
para no mezclarlos con el estado de las consultas originales (RNF-03).

Permite comparar dos modos de envío:
    hilos = 1 -> secuencial, igual que processor.py.
    hilos > 1 -> cola compartida con ThreadPoolExecutor.

Además mide el tiempo de cada consulta, reintenta una vez las que fallaron
y muestra un resumen al final. Reutiliza procesarConsulta y guardarEstado
de processor.py.

Uso:
    python estres.py                 secuencial, continuando el estado anterior
    python estres.py 2               2 hilos
    python estres.py 2 --cero        2 hilos, borrando antes data/state_pro.json
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import processor

INBOX_ESTRES = "inbox-pro"
STATE_ESTRES = "data/state_pro.json"
ESPERA_REINTENTO_POR_DEFECTO = 60  # da tiempo a que se libere el límite por minuto de Gemini


def procesarConTiempo(id_consulta, pregunta, webhook_url):
    """Llama a processor.procesarConsulta y devuelve (resultado, segundos)."""
    if pregunta == "":
        return processor.procesarConsulta(id_consulta, pregunta, webhook_url), None
    inicio = time.perf_counter()
    resultado = processor.procesarConsulta(id_consulta, pregunta, webhook_url)
    return resultado, time.perf_counter() - inicio


def nuevoInforme(hilos=1):
    return {
        "tiempos": {},
        "omitidas": 0,
        "cola_reintentos": [],
        "reintentadas": [],
        "recuperadas": [],
        "hilos": hilos,
        "duracion_real": 0.0,
    }


def seleccionarPendientes(consultas, estado, informe):
    """Devuelve las consultas nuevas o que quedaron con error."""
    pendientes = {}
    for id_consulta, pregunta in consultas.items():
        if estado.get(id_consulta, {}).get("status") in processor.FINALIZADOS:
            informe["omitidas"] += 1
        else:
            pendientes[id_consulta] = pregunta
    return pendientes


def mostrarResultado(id_consulta, resultado, segundos, prefijo=" "):
    if segundos is None:
        duracion = "    -  "
    else:
        duracion = f"{segundos:5.2f} s"
    linea = f"{prefijo} {id_consulta:<12} {resultado['status']:<13} {duracion}"
    if resultado["status"] == "error":
        linea += f"  {resultado['reason']}"
    print(linea)


def registrarResultado(estado, informe, stateFile, id_consulta, resultado, segundos):
    """Guarda el resultado y anota los errores que vale la pena reintentar."""
    estado[id_consulta] = resultado
    if segundos is not None:
        informe["tiempos"][id_consulta] = segundos
        if resultado["status"] == "error":  # las consultas vacías no se reintentan
            informe["cola_reintentos"].append(id_consulta)
    processor.guardarEstado(stateFile, estado)
    mostrarResultado(id_consulta, resultado, segundos)


def enviarConsultas(pendientes, estado, informe, webhook_url, stateFile):
    for id_consulta, pregunta in pendientes.items():
        resultado, segundos = procesarConTiempo(id_consulta, pregunta, webhook_url)
        registrarResultado(estado, informe, stateFile, id_consulta, resultado, segundos)


def enviarEnParalelo(pendientes, estado, informe, webhook_url, stateFile, hilos):
    """Los hilos solo envían a n8n. Guardar e imprimir lo hace el hilo principal,
    así dos hilos nunca escriben el archivo al mismo tiempo."""
    with ThreadPoolExecutor(max_workers=hilos) as pool:
        futuros = {pool.submit(procesarConTiempo, id_consulta, pregunta, webhook_url): id_consulta
                   for id_consulta, pregunta in pendientes.items()}
        for futuro in as_completed(futuros):
            resultado, segundos = futuro.result()
            registrarResultado(estado, informe, stateFile, futuros[futuro], resultado, segundos)


def reintentarFallidas(pendientes, estado, informe, webhook_url, stateFile, espera):
    """Reintenta una sola vez las consultas que fallaron."""
    cola = informe["cola_reintentos"]
    if not cola:
        return

    print(f"\nReintentando {len(cola)} consulta(s) en {espera} s...")
    time.sleep(espera)
    for id_consulta in cola:
        resultado, segundos = procesarConTiempo(id_consulta, pendientes[id_consulta], webhook_url)
        estado[id_consulta] = resultado
        if segundos is not None:
            informe["tiempos"][id_consulta] = segundos
        informe["reintentadas"].append(id_consulta)
        if resultado["status"] != "error":
            informe["recuperadas"].append(id_consulta)
        processor.guardarEstado(stateFile, estado)
        mostrarResultado(id_consulta, resultado, segundos, prefijo="R")


def mostrarResumen(consultas, estado, informe):
    estados = [estado.get(id_consulta, {}).get("status") for id_consulta in consultas]
    tiempos = informe["tiempos"]

    print("\n--- Resumen ---")
    print(f"Consultas:   {len(consultas)} encontradas | {len(tiempos)} enviadas | "
          f"{informe['omitidas']} omitidas")
    print(f"Resultados:  {estados.count('resolved')} resolved | "
          f"{estados.count('needs_review')} needs_review | {estados.count('error')} error")
    if informe["reintentadas"]:
        print(f"Reintentos:  {len(informe['reintentadas'])} | recuperadas {len(informe['recuperadas'])}")

    if tiempos:
        promedio = sum(tiempos.values()) / len(tiempos)
        mas_lenta = max(tiempos, key=tiempos.get)
        print(f"Tiempo:      promedio {promedio:.2f} s | min {min(tiempos.values()):.2f} s | "
              f"max {tiempos[mas_lenta]:.2f} s ({mas_lenta})")
    print(f"Duracion:    {informe['duracion_real']:.2f} s")


def ejecutarEstres(config, hilos=1, reiniciar=False):
    """Ejecuta la prueba de estrés con la cantidad de hilos indicada."""
    inbox_dir = processor.BASE_DIR / config.get("inbox_pro_dir", INBOX_ESTRES)
    state_file = processor.BASE_DIR / config.get("state_pro_file", STATE_ESTRES)
    espera = config.get("espera_reintento_segundos", ESPERA_REINTENTO_POR_DEFECTO)

    # Solo se borra el estado de estrés, nunca data/state.json
    if reiniciar and state_file.exists():
        state_file.unlink()
        print(f"Estado de estrés reiniciado: se borró {state_file.name}")

    try:
        estado = processor.cargarEstado(state_file)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")

    consultas = processor.getConsultas(inbox_dir)
    if not consultas:
        print(f"Inbox vacío ({inbox_dir.name}): no hay consultas para enviar.")
        return

    modo = "secuencial" if hilos <= 1 else f"{hilos} hilos en paralelo"
    print(f"\nPrueba de estrés ({modo}): {len(consultas)} consultas en {inbox_dir.name}/ -> {state_file.name}\n")
    informe = nuevoInforme(hilos)
    inicio = time.perf_counter()

    pendientes = seleccionarPendientes(consultas, estado, informe)
    if hilos <= 1:
        enviarConsultas(pendientes, estado, informe, config["webhook_url"], state_file)
    else:
        enviarEnParalelo(pendientes, estado, informe, config["webhook_url"], state_file, hilos)
    # Los reintentos siempre son secuenciales, para no volver a saturar el límite de Gemini
    reintentarFallidas(pendientes, estado, informe, config["webhook_url"], state_file, espera)

    informe["duracion_real"] = time.perf_counter() - inicio
    mostrarResumen(consultas, estado, informe)
    print(f"Modo:        {modo}")


if __name__ == "__main__":
    argumentos = sys.argv[1:]
    hilos = int(argumentos[0]) if argumentos and argumentos[0].isdigit() else 1
    ejecutarEstres(processor.getConfig(), max(1, hilos), reiniciar="--cero" in argumentos)
