"""Plantillas de tarea (el mensaje "user" de cada llamada), leídas de tareas.txt (texto plano)."""

import re
from pathlib import Path

from llm.prompts.lenguajes import LENGUAJES

RUTA = Path(__file__).parent / "tareas.txt"


def plantillas() -> dict[str, str]:
    """Lee tareas.txt en cada llamada (editable sin reiniciar). Clave: el nombre entre [ ]."""
    resultado: dict[str, list[str]] = {}
    actual = None
    for linea in RUTA.read_text(encoding="utf-8").splitlines():
        seccion = re.match(r"^\[([A-Z_]+)\]\s*$", linea)
        if seccion:
            actual = seccion.group(1)
            resultado[actual] = []
        elif actual:
            resultado[actual].append(linea)
    return {nombre: "\n".join(lineas).strip() for nombre, lineas in resultado.items()}


def tarea(nombre: str, lenguaje: str, **datos) -> str:
    """Rellena la plantilla `nombre` con los datos y con las piezas del lenguaje elegido."""
    disponibles = plantillas()
    if nombre not in disponibles:
        raise KeyError(f"No existe la tarea {nombre!r} en tareas.txt")
    return disponibles[nombre].format(**LENGUAJES[lenguaje], **datos)
