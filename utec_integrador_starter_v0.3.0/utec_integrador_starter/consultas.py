
class Consulta:
    """Representa la respuesta de n8n para una consulta y valida que cumpla el contrato."""
    categoriasPermitidas = ["institucion", "cursos", "inscripciones", "horarios", "calendario", "certificaciones", "fuera_de_alcance"]
    statusPermitidos = ["resolved", "needs_review"]
    fuentesPermitidas = ["institucion", "cursos", "inscripciones", "calendario", "certificaciones"]
    camposObligatorios = ["id", "category", "status", "answer", "reason", "sources"]

    def __init__(self, respuesta, idEsperado):
        """Guarda la respuesta recibida y el id que se envió a n8n."""
        self.respuesta = respuesta
        self.idEsperado = idEsperado
        self.errores = []

    def validar(self):
        """Ejecuta todas las validaciones. Lanza ValueError si encuentra problemas."""
        self.errores = []
        if not isinstance(self.respuesta, dict):
            raise ValueError("La respuesta no es un objeto JSON")

        self.validarCampos()
        if self.errores:  # si faltan campos, no se puede seguir validando
            raise ValueError("; ".join(self.errores))

        self.validarId()
        self.validarCategoria()
        self.validarStatus()
        self.validarSources()
        self.validarCoherencia()

        if self.errores:
            raise ValueError("; ".join(self.errores))
        return True

    def validarCampos(self):
        for campo in self.camposObligatorios:
            if campo not in self.respuesta:
                self.errores.append(f"falta el campo '{campo}'")
        for campo in self.respuesta:
            if campo not in self.camposObligatorios:
                self.errores.append(f"campo no permitido '{campo}'")

    def validarId(self):
        if self.respuesta["id"] != self.idEsperado:
            self.errores.append(f"el id '{self.respuesta['id']}' no coincide con '{self.idEsperado}'")

    def validarCategoria(self):
        if self.respuesta["category"] not in self.categoriasPermitidas:
            self.errores.append(f"categoría no permitida: '{self.respuesta['category']}'")

    def validarStatus(self):
        if self.respuesta["status"] not in self.statusPermitidos:
            self.errores.append(f"status no permitido: '{self.respuesta['status']}'")

    def validarSources(self):
        sources = self.respuesta["sources"]
        if not isinstance(sources, list):
            self.errores.append("sources debe ser una lista")
            return
        for fuente in sources:
            if fuente not in self.fuentesPermitidas:
                self.errores.append(f"fuente no permitida: '{fuente}'")
        if len(sources) != len(set(map(str, sources))):
            self.errores.append("sources tiene fuentes repetidas")

    def validarCoherencia(self):
        """Revisa que answer, reason y sources tengan sentido según el status."""
        status = self.respuesta["status"]
        answer = self.respuesta["answer"]
        reason = self.respuesta["reason"]
        sources = self.respuesta["sources"]

        if status == "resolved":
            if not self.esTextoNoVacio(answer):
                self.errores.append("si es resolved, answer debe tener texto")
            if reason is not None:
                self.errores.append("si es resolved, reason debe ser null")
            if isinstance(sources, list) and len(sources) == 0:
                self.errores.append("si es resolved, debe citar al menos una fuente")

        elif status == "needs_review":
            if answer is not None:
                self.errores.append("si es needs_review, answer debe ser null")
            if not self.esTextoNoVacio(reason):
                self.errores.append("si es needs_review, reason debe tener texto")

    @staticmethod
    def esTextoNoVacio(valor):
        return isinstance(valor, str) and valor.strip() != ""
