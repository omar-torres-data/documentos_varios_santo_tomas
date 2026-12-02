"""Crea el proveedor configurado. Único lugar donde se registran los proveedores disponibles.

CÓMO AGREGAR UN PROVEEDOR NUEVO (por ejemplo OpenAI):
  1. Crea llm/proveedores/<nombre>.py con una clase que herede de ProveedorLLM e
     implemente preguntar() y preguntar_en_streaming(). Traduce sus errores a ErrorLLM.
     Si usa modelos distintos a los de MODELOS, reemplaza modelo_para().
  2. Regístrala abajo en REGISTRO.
  3. En llm/configuracion/modelos.py: agrégalo a PROVEEDORES y su variable a CREDENCIALES.
  Nada más cambia: agentes, controladores e interfaz siguen igual.
"""

from typing import Callable

from llm.configuracion import modelos
from llm.proveedores.base import ProveedorLLM


def _anthropic(credencial: str, **_) -> ProveedorLLM:
    from llm.proveedores.anthropic import ProveedorAnthropic  # se importa solo si se usa
    return ProveedorAnthropic(credencial)


def _ollama(credencial: str = "", modelo: str | None = None, url: str | None = None, **_) -> ProveedorLLM:
    from llm.proveedores.ollama import ProveedorOllama
    return ProveedorOllama(modelo or modelos.MODELO_LOCAL, url or modelos.OLLAMA_URL)


def _simulado(credencial: str = "", **opciones) -> ProveedorLLM:
    from llm.proveedores.simulado import ProveedorSimulado
    return ProveedorSimulado(**opciones)


REGISTRO: dict[str, Callable[..., ProveedorLLM]] = {
    "anthropic": _anthropic,
    "ollama": _ollama,
    "simulado": _simulado,
}


def crear_proveedor(nombre: str | None = None, credencial: str | None = None, **opciones) -> ProveedorLLM:
    nombre = nombre or modelos.PROVEEDOR
    if nombre not in REGISTRO:
        raise ValueError(f"Proveedor desconocido: {nombre!r}. Disponibles: {', '.join(REGISTRO)}")
    return REGISTRO[nombre](credencial if credencial is not None else modelos.credencial(nombre), **opciones)
