#!/usr/bin/env python3
"""Procesa las consultas del inbox enviandolas a n8n y guarda el resultado."""

import json
import os
import sys
from pathlib import Path

from consultas import Consulta
from http_client import WebhookError, call_n8n

BASE_DIR = Path(__file__).resolve().parent
FINALIZADOS = ["resolved", "needs_review"]


def getConfig():
    """Lee config.json, si no existe usa config.example.json."""
    archivo = BASE_DIR / "config.json"
    if not archivo.exists():
        print("Aviso: no existe config.json, se usa config.example.json.")
        archivo = BASE_DIR / "config.example.json"

    try:
        with open(archivo, encoding="utf-8") as f:
            config = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"ERROR: no se pudo leer {archivo.name}: {e}")

    for clave in ["webhook_url", "inbox_dir", "state_file"]:
        if not config.get(clave):
            sys.exit(f"ERROR: falta '{clave}' en {archivo.name}")
    return config


def getConsultas(inbox_dir):
    """Devuelve un diccionario {id: pregunta} con los .txt del inbox."""
    if not inbox_dir.is_dir():
        sys.exit(f"ERROR: no existe la carpeta {inbox_dir}")

    consultas = {}
    for archivo in sorted(inbox_dir.glob("*.txt")):
        try:
            consultas[archivo.stem] = archivo.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            print(f"Aviso: no se pudo leer {archivo.name}")
            consultas[archivo.stem] = ""
    return consultas


def cargarEstado(stateFile):
    """Carga el estado guardado. Si el archivo esta corrupto lanza ValueError."""
    if not stateFile.exists():
        return {}
    try:
        with open(stateFile, encoding="utf-8") as f:
            estado = json.load(f)
    except (OSError, json.JSONDecodeError):
        raise ValueError(f"El archivo {stateFile} esta corrupto")
    if type(estado) != dict:
        raise ValueError(f"El archivo {stateFile} no es un diccionario")
    return estado


def guardarEstado(stateFile, estado):
    """Guarda el estado en un .tmp y despues lo reemplaza, asi no se corrompe."""
    stateFile.parent.mkdir(parents=True, exist_ok=True)
    temporal = str(stateFile) + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)
    os.replace(temporal, stateFile)


def registrarError(id_consulta, motivo):
    return {"id": id_consulta, "status": "error", "reason": motivo}


def procesarConsulta(id_consulta, pregunta, webhook_url):
    """Envia una consulta a n8n y devuelve la respuesta validada o un error."""
    if pregunta == "":
        return registrarError(id_consulta, "La consulta está vacía, no se envió a n8n")

    try:
        respuesta = call_n8n(webhook_url, {"id": id_consulta, "question": pregunta})
        Consulta(respuesta, id_consulta).validar()
        return respuesta
    except WebhookError as e:
        return registrarError(id_consulta, str(e))
    except ValueError as e:
        return registrarError(id_consulta, f"Respuesta inválida de n8n: {e}")


def enviarConsultas(consultas, estado, webhook_url, stateFile):
    """Envia las consultas pendientes y guarda el estado despues de cada una."""
    for id_consulta, pregunta in consultas.items():
        status = estado.get(id_consulta, {}).get("status")
        if status in FINALIZADOS:
            print(f"[SKIP]  {id_consulta}: ya está {status}")
            continue

        resultado = procesarConsulta(id_consulta, pregunta, webhook_url)
        estado[id_consulta] = resultado
        guardarEstado(stateFile, estado)

        if resultado["status"] == "error":
            print(f"[ERROR] {id_consulta}: {resultado['reason']}")
        else:
            print(f"[OK]    {id_consulta}: {resultado['status']}")


def ejecutar(config):
    inbox_dir = BASE_DIR / config["inbox_dir"]
    state_file = BASE_DIR / config["state_file"]

    try:
        estado = cargarEstado(state_file)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")

    consultas = getConsultas(inbox_dir)
    if not consultas:
        print("Inbox vacío: no hay consultas para enviar.")
        return

    print(f"Cantidad de consultas: {len(consultas)}")
    enviarConsultas(consultas, estado, config["webhook_url"], state_file)


if __name__ == "__main__":
    ejecutar(getConfig())
