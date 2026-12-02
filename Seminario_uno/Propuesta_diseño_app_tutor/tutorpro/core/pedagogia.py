"""Modelo pedagógico: reglas verificadas por código (no por el prompt).

- Docente (modo enseñar): explica y resuelve; no hay restricciones.
- Copiloto (modo practicar): andamiaje con pistas graduales de 3 niveles.
  El nivel lo decide el código: sube con el botón "Pista" o con intentos fallidos.
  El copiloto nunca muestra la solución; tras N fallos se ofrece ver al docente
  resolver un problema PARECIDO.
"""

import time
import uuid
from dataclasses import dataclass, field

from config import settings

DISPARADORES = ("pista", "entrega", "error_ejecucion", "inactividad", "mensaje")


@dataclass
class Ejercicio:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    problema: str = ""               # lo que se muestra en el tablero (Markdown, lo arma el código)
    enunciado: str = ""              # enunciado en texto plano: lo único que recibe el modelo
    objetivo: str = ""               # objetivo de aprendizaje
    entrada_ejemplo: str = ""        # lo que se escribe por teclado (input())
    salida_esperada: str = ""
    solucion_referencia: str = ""    # OCULTA: solo la recibe el copiloto para evaluar
    intentos: int = 0
    fallidos: int = 0
    pistas: int = 0                  # nivel de pista alcanzado (0 a MAX_NIVEL_PISTA)
    resuelto: bool = False
    ultima_entrega: str = ""
    ultima_ejecucion: dict | None = None
    ultima_actividad: float = field(default_factory=time.time)
    ayuda_inactividad_dada: bool = False
    ayudas: list = field(default_factory=list)   # historial de respuestas del copiloto

    # ---- consultas -------------------------------------------------------
    @property
    def activo(self) -> bool:
        return bool(self.problema)

    def siguiente_nivel_pista(self) -> int:
        return min(self.pistas + 1, settings.MAX_NIVEL_PISTA)

    def puede_pedir_pista(self) -> bool:
        return self.activo and not self.resuelto and self.pistas < settings.MAX_NIVEL_PISTA

    def ofrecer_docente(self) -> bool:
        """Tras varios fallos, se ofrece ver al docente resolver un problema parecido."""
        return self.activo and not self.resuelto and self.fallidos >= settings.INTENTOS_PARA_AYUDA_DOCENTE

    def inactivo(self, ahora: float | None = None) -> bool:
        ahora = time.time() if ahora is None else ahora
        return (self.activo and not self.resuelto and not self.ayuda_inactividad_dada
                and ahora - self.ultima_actividad >= settings.INACTIVIDAD_S)

    # ---- transiciones ----------------------------------------------------
    def registrar_actividad(self):
        self.ultima_actividad = time.time()

    def nivel_autorizado(self, disparador: str) -> int:
        """Nivel de pista que el código autoriza para este disparador."""
        if disparador == "pista":
            self.pistas = self.siguiente_nivel_pista()   # pedir pista sube el nivel
            return self.pistas
        if disparador == "entrega":
            return self.siguiente_nivel_pista()           # si falla, recibe el siguiente nivel
        return max(self.pistas, 1)                        # error, inactividad o mensaje: nivel actual

    def registrar_entrega(self, entrega: str):
        self.intentos += 1
        self.ultima_entrega = entrega
        self.registrar_actividad()

    def registrar_respuesta(self, disparador: str, estado: str, nivel_usado: int, valida: bool = True):
        """Actualiza el estado según el diagnóstico del copiloto."""
        if disparador == "inactividad":
            self.ayuda_inactividad_dada = True
        if not valida:
            return  # una respuesta inválida del modelo no penaliza al estudiante
        if estado == "correcto" and disparador == "entrega":
            self.resuelto = True
            return
        if disparador == "entrega":
            self.fallidos += 1
        self.pistas = max(self.pistas, min(nivel_usado, settings.MAX_NIVEL_PISTA))
