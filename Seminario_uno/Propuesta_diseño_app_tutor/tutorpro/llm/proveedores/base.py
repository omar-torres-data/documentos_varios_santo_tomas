"""Contrato que debe cumplir cualquier proveedor de modelos de lenguaje.

Los agentes (docente, copiloto, ejercicios) solo conocen esta interfaz: nunca importan
el SDK de un proveedor. Para agregar uno nuevo basta con implementar ProveedorLLM.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Callable, Iterator

from llm.configuracion import modelos


class ErrorLLM(Exception):
    """Falla al llamar al modelo, con un mensaje apto para mostrar al estudiante."""


@dataclass
class Peticion:
    """Todo lo que se le envía al modelo en una llamada."""
    sistema: str                    # prompt de sistema
    mensajes: list[dict]            # [{"role": "user"|"assistant", "content": str}]
    max_tokens: int
    modelo: str
    esfuerzo: str | None = None     # nivel de razonamiento, si el proveedor lo soporta
    agente: str = ""                # metadatos para la telemetría: quién llama…
    tarea: str = ""                 # …para qué…
    version_prompt: str = ""        # …y con qué versión del prompt de sistema


@dataclass
class Uso:
    """Consumo de una llamada."""
    entrada: int = 0                # tokens de entrada
    salida: int = 0                 # tokens de salida
    latencia_ms: int = 0
    extra: dict = field(default_factory=dict)


AlTerminar = Callable[[Uso], None]


class ProveedorLLM(ABC):
    """Interfaz mínima: preguntar (respuesta completa) y preguntar en streaming (por trozos)."""

    nombre: str = "base"

    def modelo_para(self, agente: str) -> str:
        """Modelo que usa `agente` con este proveedor. Por defecto, el de llm/configuracion/modelos.py;
        un proveedor con otro catálogo (p. ej. el local) lo reemplaza."""
        return modelos.MODELOS[agente]

    @abstractmethod
    def preguntar(self, peticion: Peticion) -> tuple[str, Uso]:
        """Envía la petición y devuelve la respuesta completa y el consumo. Lanza ErrorLLM si falla."""

    @abstractmethod
    def preguntar_en_streaming(self, peticion: Peticion, al_terminar: AlTerminar | None = None) -> Iterator[str]:
        """Envía la petición y entrega la respuesta en trozos a medida que llega.

        Al final llama `al_terminar(uso)`. Si quien consume los trozos deja de pedirlos
        (botón Detener), el generador se cierra y la conexión con el modelo se corta.
        Lanza ErrorLLM si falla."""
