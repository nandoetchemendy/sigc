import json
import sys
import time
from pathlib import Path
from consultas import Consulta
from http_client import WebhookError, call_n8n
import re

# Carpeta del proyecto (donde está este archivo)
BASE_DIR = Path(__file__).resolve().parent
INBOX_DIR = BASE_DIR / "inbox"

# Estados que ya no se vuelven a enviar
FINALIZADOS = ["resolved", "needs_review"]
CONSULTAS = []
CONSULTAS_SIN_RESPONDER = []
CONSULTAS_RESPUESTAS = []

#getConfig: Metodo llamado para leer la configuración de Json
#Es donde se guarda el Webhook de N8N y el nombre de la carpeta base   

def getConfig() -> dict:
    """Lee config.json; si no existe, usa config.example.json."""
    archivo = BASE_DIR / "config.json"
    if not archivo.exists():
        archivo = BASE_DIR / "config.example.json"
    return json.loads(archivo.read_text(encoding="utf-8"))


#Metodo para obtener todas las consultas de la carpeta Inbox
def getConsultas(inbox_dir: Path = INBOX_DIR) -> dict:
    """Lee todos los .txt del inbox y devuelve {id: pregunta}.
    El id es el nombre del archivo sin extensión (consulta_001.txt -> consulta_001).
    """
    consultas = {}
    for archivo in sorted(inbox_dir.glob("*.txt")):
        # los archivos vacíos quedan como "" para registrarlos como error
        consultas[archivo.stem] = archivo.read_text(encoding="utf-8").strip()
    return consultas

#Metodo para cargar el estado de las consultas desde el archivo json
def cargarEstado(stateFile: Path) -> dict:
    """Si existe el archivo de estado lo carga; si no, empieza con un diccionario vacío.
    Si el archivo está corrupto lanza ValueError y NO lo modifica.
    """
    if not stateFile.exists():
        return {}
    texto = stateFile.read_text(encoding="utf-8")
    try:
        estado = json.loads(texto)
    except json.JSONDecodeError as exc:
        raise ValueError(f"El archivo de estado {stateFile} está corrupto: {exc}")
    if not isinstance(estado, dict):
        raise ValueError(f"El archivo de estado {stateFile} no contiene un diccionario")
    return estado


#Metodo para guardar el estado de los archivos
def guardarEstado(stateFile: Path, estado: dict) -> None:
    """Guarda el diccionario de estados como JSON."""
    stateFile.parent.mkdir(parents=True, exist_ok=True)  # por si no existe data/
    texto = json.dumps(estado, ensure_ascii=False, indent=2)
    stateFile.write_text(texto, encoding="utf-8")


def registrarError(id_consulta: str, motivo: str) -> dict:
    """Arma el registro de una consulta que falló por un problema técnico."""
    return {"id": id_consulta, "status": "error", "reason": motivo}

def es_pregunta(texto):
    texto = texto.strip()
    return bool(re.search(r'[?¿]', texto))

#Metodo para enviar consultas a N8N
def enviarConsultas(consultas: dict, estado: dict, webhook_url: str, stateFile: Path) -> tuple[dict, dict]:
    """Envía cada consulta a n8n, guarda el resultado en estado y lo persiste.
    Si falla el Webhook, se registra la consulta con status "error"
    para que pueda reintentarse en una ejecución posterior.
    Devuelve (estado, tiempos), donde tiempos es {id: segundos} de cada consulta enviada a n8n.
    """
    tiempos = {}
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
            # Cronómetro: mide el viaje completo Python -> n8n -> Gemini -> n8n -> Python
            inicio = time.perf_counter()
            try:
                respuesta = call_n8n(webhook_url, payload)
                Consulta(respuesta, id_consulta).validar()
                estado[id_consulta] = respuesta
            except WebhookError as exc:  # fallo de conexión o JSON inválido
                estado[id_consulta] = registrarError(id_consulta, str(exc))
            except ValueError as exc:  # la respuesta no cumple el contrato
                estado[id_consulta] = registrarError(id_consulta, f"Respuesta inválida de n8n: {exc}")
            finally:
                tiempos[id_consulta] = time.perf_counter() - inicio

        # 3. Se guarda después de cada consulta para no perder resultados
        guardarEstado(stateFile, estado)
        resultado = estado[id_consulta]
        duracion = f" ({tiempos[id_consulta]:.2f} s)" if id_consulta in tiempos else ""
        if resultado["status"] == "error":
            print(f"[ERROR] {id_consulta}: {resultado['reason']}{duracion}")
        else:
            print(f"[OK]    {id_consulta}: {resultado['status']}{duracion}")
    return estado, tiempos


def mostrarTiempos(tiempos: dict) -> None:
    """Muestra un resumen de cuánto demoraron las consultas enviadas a n8n."""
    if not tiempos:
        print("No se enviaron consultas a n8n, no hay tiempos para mostrar.")
        return
    valores = list(tiempos.values())
    mas_lenta = max(tiempos, key=tiempos.get)
    print("\n--- Tiempos de respuesta (flujo completo con n8n) ---")
    print(f"Consultas medidas: {len(valores)}")
    print(f"Tiempo total:      {sum(valores):.2f} s")
    print(f"Promedio:          {sum(valores) / len(valores):.2f} s")
    print(f"Más rápida:        {min(valores):.2f} s")
    print(f"Más lenta:         {tiempos[mas_lenta]:.2f} s ({mas_lenta})")







if __name__ == "__main__":
    config = getConfig()
    stateFile = BASE_DIR / config["state_file"]
    inboxDir = BASE_DIR / config["inbox_dir"]

    try:
        estado = cargarEstado(stateFile)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        print("No se modificó el archivo. Revíselo antes de volver a ejecutar.")
        sys.exit(1)

    consultas = getConsultas(inboxDir)
    if not consultas:
        print("Inbox vacío: no hay consultas para enviar.")
        sys.exit(0)

    print(f"Cantidad de consultas: {len(consultas)}")
    estado, tiempos = enviarConsultas(consultas, estado, config["webhook_url"], stateFile)
    mostrarTiempos(tiempos)
