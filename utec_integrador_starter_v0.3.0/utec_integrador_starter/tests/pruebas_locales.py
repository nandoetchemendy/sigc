"""Pruebas técnicas locales del SIGC (no forman parte del flujo oficial).

Comprueban el comportamiento de processor.py, consultas.py, estres.py y chatbot.py
SIN usar n8n ni Gemini: levantan un Webhook simulado en 127.0.0.1 que devuelve
respuestas controladas. Así se pueden repetir las pruebas sin consumir cuota de
Gemini y sin tocar inbox/ ni data/state.json: cada prueba trabaja en una carpeta
temporal propia que se borra al terminar.

Uso (desde la carpeta del proyecto):
    python -m unittest tests.pruebas_locales -v

Solo usa la biblioteca estándar de Python.
"""

import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

PROYECTO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROYECTO))

import chatbot  # noqa: E402
import estres  # noqa: E402
import processor  # noqa: E402


# ---------------------------------------------------------------------------
# Webhook simulado
# ---------------------------------------------------------------------------

def respuestaValida(id_consulta: str) -> dict:
    """Respuesta que cumple el contrato (resolved con una fuente)."""
    return {"id": id_consulta, "category": "cursos", "status": "resolved",
            "answer": "Respuesta simulada.", "reason": None, "sources": ["cursos"]}


class WebhookSimulado:
    """Servidor HTTP local que imita al Webhook de n8n.

    `comportamiento(id, numero_de_llamada)` devuelve (codigo_http, cuerpo).
    Registra cada solicitud recibida para poder contar las llamadas.
    """

    def __init__(self, comportamiento=None):
        self.llamadas = []
        self.comportamiento = comportamiento or (lambda id_, n: (200, respuestaValida(id_)))
        servidor = self

        class Manejador(BaseHTTPRequestHandler):
            def do_POST(self):
                largo = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(largo).decode("utf-8"))
                servidor.llamadas.append(payload["id"])
                n = servidor.llamadas.count(payload["id"])
                codigo, cuerpo = servidor.comportamiento(payload["id"], n)
                datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode("utf-8")
                self.send_response(codigo)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(datos)

            def log_message(self, *args):  # silencia el log del servidor
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/webhook/consultas"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def cerrar(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def puertoCerrado() -> str:
    """URL a un puerto local donde no escucha nadie (simula n8n detenido)."""
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    puerto = s.getsockname()[1]
    s.close()
    return f"http://127.0.0.1:{puerto}/webhook/consultas"


# ---------------------------------------------------------------------------
# Base común: carpeta temporal con inbox/ y data/
# ---------------------------------------------------------------------------

class BaseSIGC(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sigc_prueba_"))
        self.inbox = self.tmp / "inbox"
        self.inbox.mkdir()
        self.state = self.tmp / "data" / "state.json"
        self.servidor = None

    def tearDown(self):
        if self.servidor:
            self.servidor.cerrar()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def escribirConsultas(self, consultas: dict):
        for id_consulta, texto in consultas.items():
            (self.inbox / f"{id_consulta}.txt").write_text(texto, encoding="utf-8")

    def config(self, url: str) -> dict:
        # Rutas absolutas: BASE_DIR / ruta_absoluta == ruta_absoluta
        return {"webhook_url": url, "inbox_dir": str(self.inbox), "state_file": str(self.state),
                "espera_reintento_segundos": 0}

    def ejecutar(self, url: str) -> str:
        salida = io.StringIO()
        with redirect_stdout(salida):
            processor.ejecutar(self.config(url))
        return salida.getvalue()

    def leerEstado(self) -> dict:
        return json.loads(self.state.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Pruebas
# ---------------------------------------------------------------------------

class PT01InboxVacio(BaseSIGC):
    def test_inbox_vacio_no_envia_solicitudes(self):
        self.servidor = WebhookSimulado()
        salida = self.ejecutar(self.servidor.url)
        self.assertIn("Inbox vacío", salida)
        self.assertEqual(self.servidor.llamadas, [])
        self.assertFalse(self.state.exists())


class PT02ConsultaVacia(BaseSIGC):
    def test_vacia_y_solo_espacios_se_registran_como_error_sin_llamar(self):
        self.servidor = WebhookSimulado()
        self.escribirConsultas({"consulta_vacia": "", "consulta_espacios": "   \n  "})
        self.ejecutar(self.servidor.url)
        estado = self.leerEstado()
        self.assertEqual(self.servidor.llamadas, [])
        for id_consulta in ("consulta_vacia", "consulta_espacios"):
            self.assertEqual(estado[id_consulta]["status"], "error")
            self.assertIn("vacía", estado[id_consulta]["reason"])


class PT03Persistencia(BaseSIGC):
    def test_segunda_ejecucion_no_reenvia_finalizadas(self):
        self.servidor = WebhookSimulado()
        self.escribirConsultas({"c1": "¿Pregunta 1?", "c2": "¿Pregunta 2?", "c3": "¿Pregunta 3?"})
        self.ejecutar(self.servidor.url)
        self.assertEqual(sorted(self.servidor.llamadas), ["c1", "c2", "c3"])
        primera = self.leerEstado()

        salida = self.ejecutar(self.servidor.url)
        self.assertEqual(len(self.servidor.llamadas), 3, "no debe haber llamadas nuevas")
        self.assertEqual(salida.count("[SKIP]"), 3)
        self.assertEqual(self.leerEstado(), primera)

    def test_id_nuevo_se_procesa_sin_repetir_finalizadas(self):
        self.servidor = WebhookSimulado()
        self.escribirConsultas({"c1": "¿Pregunta 1?", "c2": "¿Pregunta 2?"})
        self.ejecutar(self.servidor.url)
        self.escribirConsultas({"c3": "¿Pregunta nueva?"})
        self.ejecutar(self.servidor.url)
        self.assertEqual(self.servidor.llamadas, ["c1", "c2", "c3"])

    def test_error_se_reintenta_en_ejecucion_posterior(self):
        # c2 falla con HTTP 500 en la 1ra ejecución y responde bien en la siguiente (DD-08).
        def comportamiento(id_, n):
            if id_ == "c2" and n == 1:
                return 500, {"message": "error simulado"}
            return 200, respuestaValida(id_)
        self.servidor = WebhookSimulado(comportamiento)
        self.escribirConsultas({"c1": "¿Pregunta 1?", "c2": "¿Pregunta 2?"})
        self.ejecutar(self.servidor.url)
        self.assertEqual(self.leerEstado()["c2"]["status"], "error")

        self.ejecutar(self.servidor.url)
        self.assertEqual(self.servidor.llamadas, ["c1", "c2", "c2"], "un intento por ejecución")
        self.assertEqual(self.leerEstado()["c2"]["status"], "resolved")
        self.assertEqual(self.leerEstado()["c1"]["status"], "resolved")


class PT04ContratoInvalido(BaseSIGC):
    CASOS = {
        "falta_campo": lambda r: {k: v for k, v in r.items() if k != "sources"},
        "campo_extra": lambda r: {**r, "extra": 1},
        "id_distinto": lambda r: {**r, "id": "otro"},
        "categoria_invalida": lambda r: {**r, "category": "deportes"},
        "status_error": lambda r: {**r, "status": "error"},
        "resolved_sin_fuentes": lambda r: {**r, "sources": []},
        "resolved_con_reason": lambda r: {**r, "reason": "motivo"},
        "resolved_sin_answer": lambda r: {**r, "answer": ""},
        "needs_review_con_answer": lambda r: {**r, "status": "needs_review", "reason": "x"},
        "needs_review_sin_reason": lambda r: {**r, "status": "needs_review", "answer": None},
        "fuente_desconocida": lambda r: {**r, "sources": ["horarios"]},
        "fuentes_duplicadas": lambda r: {**r, "sources": ["cursos", "cursos"]},
        "sources_no_lista": lambda r: {**r, "sources": "cursos"},
    }

    def test_cada_incumplimiento_queda_en_error_y_no_afecta_a_otros(self):
        def comportamiento(id_, n):
            r = respuestaValida(id_)
            return 200, self.CASOS[id_](r) if id_ in self.CASOS else r
        self.servidor = WebhookSimulado(comportamiento)
        self.escribirConsultas({**{k: "¿Pregunta?" for k in self.CASOS}, "valida": "¿Pregunta?"})
        self.ejecutar(self.servidor.url)
        estado = self.leerEstado()
        for id_consulta in self.CASOS:
            with self.subTest(caso=id_consulta):
                self.assertEqual(estado[id_consulta]["status"], "error")
                self.assertIn("Respuesta inválida", estado[id_consulta]["reason"])
        self.assertEqual(estado["valida"]["status"], "resolved")
        # Un incumplimiento de contrato no se reintenta en la misma ejecución
        self.assertEqual(len(self.servidor.llamadas), len(self.CASOS) + 1)

    def test_json_invalido_o_no_objeto(self):
        def comportamiento(id_, n):
            return 200, b"esto no es json" if id_ == "texto" else [1, 2]
        self.servidor = WebhookSimulado(comportamiento)
        self.escribirConsultas({"texto": "¿P?", "lista": "¿P?"})
        self.ejecutar(self.servidor.url)
        estado = self.leerEstado()
        self.assertIn("JSON inválido", estado["texto"]["reason"])
        self.assertIn("objeto JSON", estado["lista"]["reason"])


class PT05EstadoCorrupto(BaseSIGC):
    def test_estado_corrupto_se_informa_y_no_se_sobrescribe(self):
        self.servidor = WebhookSimulado()
        self.escribirConsultas({"c1": "¿Pregunta?"})
        self.state.parent.mkdir()
        contenido = b'{"c1": {"status": "resolved", '  # JSON cortado (copia de prueba)
        self.state.write_bytes(contenido)
        with self.assertRaises(SystemExit) as ctx, redirect_stdout(io.StringIO()):
            processor.ejecutar(self.config(self.servidor.url))
        self.assertIn("corrupto", str(ctx.exception))
        self.assertEqual(self.state.read_bytes(), contenido, "el archivo debe quedar idéntico")
        self.assertEqual(self.servidor.llamadas, [])

    def test_estado_que_no_es_diccionario(self):
        self.state.parent.mkdir()
        self.state.write_text("[1, 2, 3]", encoding="utf-8")
        with self.assertRaises(ValueError):
            processor.cargarEstado(self.state)


class PT06FalloConexion(BaseSIGC):
    def test_n8n_detenido_registra_error_y_conserva_resultados(self):
        self.servidor = WebhookSimulado()
        self.escribirConsultas({"c1": "¿Pregunta 1?"})
        self.ejecutar(self.servidor.url)              # c1 queda resolved
        self.escribirConsultas({"c2": "¿Pregunta 2?"})

        self.ejecutar(puertoCerrado())                 # n8n "apagado"
        estado = self.leerEstado()
        self.assertEqual(estado["c1"]["status"], "resolved")
        self.assertEqual(estado["c2"]["status"], "error")
        self.assertIn("No se pudo leer la respuesta del Webhook", estado["c2"]["reason"])

        self.ejecutar(self.servidor.url)              # n8n "restablecido"
        estado = self.leerEstado()
        self.assertEqual(estado["c2"]["status"], "resolved")
        self.assertEqual(self.servidor.llamadas, ["c1", "c2"], "c1 no se reenvía")


class PT07ReintentoControlado(BaseSIGC):
    """Modificación evaluada: un único reintento al final de la ejecución (estres.py)."""

    def ejecutarEstres(self, hilos=1):
        self.state_pro = self.tmp / "data" / "state_pro.json"
        config = {**self.config(self.servidor.url),
                  "inbox_pro_dir": str(self.inbox), "state_pro_file": str(self.state_pro)}
        salida = io.StringIO()
        with redirect_stdout(salida):
            estres.ejecutarEstres(config, hilos=hilos)
        return salida.getvalue(), json.loads(self.state_pro.read_text(encoding="utf-8"))

    def test_fallo_transitorio_se_recupera_en_la_misma_ejecucion(self):
        def comportamiento(id_, n):
            return (500, {"message": "x"}) if (id_ == "c1" and n == 1) else (200, respuestaValida(id_))
        self.servidor = WebhookSimulado(comportamiento)
        self.escribirConsultas({"c1": "¿Pregunta 1?", "c2": "¿Pregunta 2?"})
        salida, estado = self.ejecutarEstres()
        self.assertEqual(estado["c1"]["status"], "resolved")
        self.assertIn("recuperadas 1", salida)
        self.assertEqual(self.servidor.llamadas, ["c1", "c2", "c1"])

    def test_fallo_persistente_no_se_reintenta_indefinidamente(self):
        self.servidor = WebhookSimulado(lambda id_, n: (500, {"message": "x"}))
        self.escribirConsultas({"c1": "¿Pregunta?", "vacia": ""})
        salida, estado = self.ejecutarEstres()
        self.assertEqual(self.servidor.llamadas, ["c1", "c1"], "1 intento + 1 reintento; la vacía no se envía")
        self.assertEqual(estado["c1"]["status"], "error")
        self.assertEqual(estado["vacia"]["status"], "error")

    def test_flujo_oficial_hace_un_solo_intento(self):
        self.servidor = WebhookSimulado(lambda id_, n: (500, {"message": "x"}))
        self.escribirConsultas({"c1": "¿Pregunta?"})
        self.ejecutar(self.servidor.url)
        self.assertEqual(self.servidor.llamadas, ["c1"])


class PT08Configuracion(BaseSIGC):
    def test_configuracion_invalida_termina_sin_tocar_estado(self):
        (self.tmp / "config.json").write_text("{ no es json", encoding="utf-8")
        with mock.patch.object(processor, "BASE_DIR", self.tmp), \
                self.assertRaises(SystemExit) as ctx:
            processor.getConfig()
        self.assertIn("no se pudo leer config.json", str(ctx.exception))

    def test_configuracion_sin_webhook(self):
        (self.tmp / "config.json").write_text('{"inbox_dir": "inbox", "state_file": "s.json"}',
                                              encoding="utf-8")
        with mock.patch.object(processor, "BASE_DIR", self.tmp), \
                self.assertRaises(SystemExit) as ctx:
            processor.getConfig()
        self.assertIn("webhook_url", str(ctx.exception))


class PT09EstresConHilos(BaseSIGC):
    def test_dos_hilos_procesan_todo_y_el_estado_queda_valido(self):
        self.servidor = WebhookSimulado()
        self.escribirConsultas({f"e{i:03d}": f"¿Pregunta {i}?" for i in range(1, 21)})
        state_pro = self.tmp / "data" / "state_pro.json"
        config = {**self.config(self.servidor.url),
                  "inbox_pro_dir": str(self.inbox), "state_pro_file": str(state_pro)}
        with redirect_stdout(io.StringIO()):
            estres.ejecutarEstres(config, hilos=2, reiniciar=True)
        estado = json.loads(state_pro.read_text(encoding="utf-8"))
        self.assertEqual(len(estado), 20)
        self.assertTrue(all(v["status"] == "resolved" for v in estado.values()))
        self.assertEqual(sorted(self.servidor.llamadas), sorted(estado))
        self.assertFalse(self.state.exists(), "no debe tocar el estado oficial")


class PT10Chatbot(BaseSIGC):
    def test_chatbot_ignora_vacias_y_guarda_conversacion(self):
        self.servidor = WebhookSimulado()
        chat_state = self.tmp / "data" / "chatbot.json"
        config = {**self.config(self.servidor.url), "chatbot_state_file": str(chat_state)}
        entradas = iter(["", "¿Cuánto dura Programación Inicial?", "salir"])
        # BASE_DIR apunta a la carpeta temporal para que el mensaje final pueda mostrar la ruta relativa
        with mock.patch("builtins.input", lambda *_: next(entradas)), \
                mock.patch.object(processor, "BASE_DIR", self.tmp), redirect_stdout(io.StringIO()):
            chatbot.ejecutarChatbot(config)
        historial = json.loads(chat_state.read_text(encoding="utf-8"))
        self.assertEqual(list(historial), ["chat_001"])
        self.assertEqual(historial["chat_001"]["question"], "¿Cuánto dura Programación Inicial?")
        self.assertEqual(self.servidor.llamadas, ["chat_001"])


if __name__ == "__main__":
    os.chdir(PROYECTO)
    unittest.main(verbosity=2)
