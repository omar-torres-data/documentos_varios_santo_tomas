"""Prompt de sistema organizado en 7 bloques: rol, contexto, tarea, comportamiento,
filtros, formato de salida y ejemplos.

Cada agente tiene su archivo de TEXTO PLANO en llm/prompts/sistema/<agente>.txt, con una
línea [BLOQUE] antes de cada uno, por ejemplo [ROL] o [FORMATO DE SALIDA]. Sin Markdown.
Se lee en cada llamada: se puede editar sin reiniciar la app.
"""

import hashlib
import re
from dataclasses import dataclass, fields
from pathlib import Path

CARPETA_SISTEMA = Path(__file__).parent / "sistema"

# Encabezado en el archivo → campo de la clase
BLOQUES = {
    "ROL": "rol",
    "CONTEXTO": "contexto",
    "TAREA": "tarea",
    "COMPORTAMIENTO": "comportamiento",
    "FILTROS": "filtros",
    "FORMATO DE SALIDA": "formato_salida",
    "EJEMPLOS": "ejemplos",
}
TITULOS = {campo: encabezado for encabezado, campo in BLOQUES.items()}

# Orden de envío: lo estable primero y el contexto (que cambia en cada sesión) al final.
# Así el inicio del prompt se repite idéntico entre llamadas y se puede cachear.
ORDEN_ENVIO = ("rol", "tarea", "comportamiento", "filtros", "formato_salida", "ejemplos", "contexto")


class ErrorPrompt(ValueError):
    """El archivo del prompt no tiene la estructura esperada."""


class _ConservarFaltantes(dict):
    """Para format_map: deja {variable} tal cual si no se proporcionó."""
    def __missing__(self, clave):
        return "{" + clave + "}"


@dataclass(frozen=True)
class PromptSistema:
    rol: str
    contexto: str
    tarea: str
    comportamiento: str
    filtros: str
    formato_salida: str
    ejemplos: str

    @classmethod
    def desde_texto(cls, texto: str, origen: str = "prompt") -> "PromptSistema":
        """Lee las secciones '[BLOQUE]'. Exige los 7 bloques (EJEMPLOS puede estar vacío)."""
        secciones: dict[str, list[str]] = {}
        actual = None
        for linea in texto.splitlines():
            encabezado = re.match(r"^\[(.+?)\]\s*$", linea)
            if encabezado and encabezado.group(1).upper() in BLOQUES:
                actual = BLOQUES[encabezado.group(1).upper()]
                secciones[actual] = []
            elif actual:
                secciones[actual].append(linea)
        faltan = [titulo for titulo, campo in BLOQUES.items() if campo not in secciones]
        if faltan:
            raise ErrorPrompt(f"{origen}: faltan los bloques {', '.join(faltan)}")
        datos = {campo: "\n".join(lineas).strip() for campo, lineas in secciones.items()}
        vacios = [TITULOS[c] for c, v in datos.items() if not v and c != "ejemplos"]
        if vacios:
            raise ErrorPrompt(f"{origen}: los bloques {', '.join(vacios)} están vacíos")
        return cls(**datos)

    def renderizar(self, **contexto) -> str:
        """Texto final del prompt de sistema. Solo el bloque CONTEXTO recibe variables."""
        partes = []
        for campo in ORDEN_ENVIO:
            valor = getattr(self, campo)
            if campo == "contexto":
                valor = valor.format_map(_ConservarFaltantes(contexto))
            if valor:
                partes.append(f"[{TITULOS[campo]}]\n{valor}")
        return "\n\n".join(partes)

    @property
    def version(self) -> str:
        """Huella corta del contenido: permite saber qué versión del prompt produjo cada respuesta."""
        texto = "\x1f".join(getattr(self, f.name) for f in fields(self))
        return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:8]


def cargar(agente: str) -> PromptSistema:
    """Carga llm/prompts/sistema/<agente>.txt."""
    ruta = CARPETA_SISTEMA / f"{agente}.txt"
    return PromptSistema.desde_texto(ruta.read_text(encoding="utf-8"), origen=ruta.name)
