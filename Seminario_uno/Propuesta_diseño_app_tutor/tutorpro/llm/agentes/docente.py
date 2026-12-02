"""Agente DOCENTE: enseña. Una función por acción pedagógica.

Principio: el modelo SOLO recibe la pregunta y el contexto mínimo, y responde. El código
hace el resto (decidir si va al chat o al tablero, guardar, dar formato, medir).
- El modelo nunca recibe el tablero ni sabe que existe.
- Las tareas del tablero (explicar, clase) no envían historial.
- Solo el chat envía historial corto (administrado por GestorHistorial).
- Todas respetan el lenguaje elegido por el estudiante (natural o Python).
"""

from dataclasses import dataclass
from typing import Iterator

from llm.agentes import ejercicios
from llm.configuracion import limites, modelos
from llm.memoria.historial import GestorHistorial
from llm.prompts import bloques
from llm.prompts.lenguajes import nombre_lenguaje
from llm.prompts.tareas import tarea
from llm.proveedores.base import ErrorLLM, Peticion, ProveedorLLM
from utils.texto import recortar

AGENTE = "docente"
TAREAS_DE_RESPUESTA = {
    "ensenar": "RESPONDER_ENSENAR",      # pestañas Aprender y El profesor resuelve
    "practicar": "RESPONDER_PRACTICAR",  # mientras practica: sin solución
    "concepto": "RESPONDER_CONCEPTO",    # derivación desde el copiloto
    "simple": "RESPONDER_SIMPLE",        # cualquier otra pestaña
}


@dataclass
class Perfil:
    nombre: str
    experiencia: str
    tema: str
    nivel: str          # descripción del nivel para el modelo
    color_nivel: str    # 🟢 / 🟡 / 🔴
    lenguaje: str       # "natural" | "python"

    def contexto(self) -> dict:
        """Variables del bloque CONTEXTO de los prompts de sistema."""
        return {"nombre": self.nombre, "experiencia": self.experiencia, "tema": self.tema,
                "nivel": self.nivel, "lenguaje": nombre_lenguaje(self.lenguaje)}


def _sin_errores(trozos: Iterator[str]) -> Iterator[str]:
    """Si el proveedor falla a mitad de la respuesta, muestra un aviso amable en lugar de romper."""
    try:
        yield from trozos
    except ErrorLLM as e:
        yield f"\n\n❌ {e}"


class Docente:
    def __init__(self, proveedor: ProveedorLLM, perfil: Perfil, historial: GestorHistorial | None = None):
        self.proveedor = proveedor
        self.perfil = perfil
        self.historial = historial or GestorHistorial()
        prompt = bloques.cargar(AGENTE)
        self.sistema = prompt.renderizar(**perfil.contexto())
        self.version_prompt = prompt.version

    def _preguntar_al_modelo(self, nombre_tarea: str, tipo: str, esfuerzo: str | None,
                             historial: list[dict] | None = None, **datos) -> Iterator[str]:
        """PASO 5 de 8: arma la petición (sistema + historial + tarea) y la envía en streaming."""
        mensaje = tarea(nombre_tarea, self.perfil.lenguaje, **datos)
        peticion = Peticion(
            sistema=self.sistema,
            mensajes=(historial or []) + [{"role": "user", "content": mensaje}],
            max_tokens=limites.MAX_TOKENS[tipo], modelo=self.proveedor.modelo_para(AGENTE),
            esfuerzo=esfuerzo, agente=AGENTE, tarea=nombre_tarea.lower(),
            version_prompt=self.version_prompt,
        )
        return _sin_errores(self.proveedor.preguntar_en_streaming(peticion))

    # ------------------------------------------------------------ enseñar (tablero)
    def explicar(self) -> Iterator[str]:
        return self._preguntar_al_modelo("EXPLICAR", "explicar", modelos.ESFUERZO[AGENTE],
                                         tema=self.perfil.tema)

    def clase(self) -> Iterator[str]:
        return self._preguntar_al_modelo("CLASE", "clase", modelos.ESFUERZO[AGENTE],
                                         tema=self.perfil.tema, nivel=self.perfil.nivel)

    # ------------------------------------------------------------ practicar
    def generar_ejercicio(self) -> dict:
        """Ejercicio con solución de referencia oculta (lo revisa el copiloto)."""
        return ejercicios.generar(self.proveedor, self.perfil)

    # ------------------------------------------------------------ chat
    def responder(self, pregunta: str, chat: list[dict], modo: str, ejercicio: str = "") -> Iterator[str]:
        """modo: 'ensenar', 'practicar', 'concepto' o 'simple'.

        `ejercicio`: solo en modo practicar, el enunciado (sin solución) para que el docente
        sepa sobre qué trabaja el estudiante.
        """
        return self._preguntar_al_modelo(
            TAREAS_DE_RESPUESTA[modo], "responder", modelos.ESFUERZO["docente_chat"],
            self.historial.preparar(chat), pregunta=pregunta,
            ejercicio=recortar(ejercicio, limites.MAX_CHARS_EJERCICIO) or "(sin ejercicio)",
        )
