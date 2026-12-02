"""Filtro de fuga: impide mostrar un mensaje que contenga la solución de referencia.

Lo aplica el backend después de cada respuesta del copiloto (no depende del modelo).
"""

import re
from difflib import SequenceMatcher

MIN_CHARS_LINEA = 12      # líneas más cortas (p. ej. "Fin", "else:") no cuentan como fuga
UMBRAL_SIMILITUD = 0.80   # similitud de un bloque de código del mensaje con la solución completa


def normalizar(linea: str) -> str:
    """Quita comentarios, espacios y mayúsculas para comparar contenido, no formato."""
    linea = re.sub(r"#.*$", "", linea)          # comentarios de Python
    linea = re.sub(r"//.*$", "", linea)         # comentarios estilo pseudocódigo
    linea = linea.replace("`", "").replace("'", '"')  # comillas simples = dobles
    return re.sub(r"\s+", "", linea).lower()


def _lineas_significativas(texto: str) -> list[str]:
    return [n for n in (normalizar(l) for l in texto.splitlines()) if len(n) >= MIN_CHARS_LINEA]


def _bloques_codigo(texto: str) -> list[str]:
    return re.findall(r"```[^\n]*\n(.*?)```", texto, flags=re.S)


def contiene_solucion(mensaje: str, solucion: str) -> bool:
    """True si el mensaje revela la solución (literal o casi literal)."""
    if not mensaje or not solucion:
        return False
    sol = _lineas_significativas(solucion)
    if not sol:
        return False
    # Se normaliza línea por línea (para quitar comentarios sin borrar lo que sigue) y luego se une
    mensaje_plano = "".join(normalizar(l) for l in mensaje.splitlines())
    coincidencias = sum(1 for linea in sol if linea in mensaje_plano)
    if coincidencias >= min(2, len(sol)):
        return True
    sol_unida = "".join(sol)
    for bloque in _bloques_codigo(mensaje) + [mensaje]:
        bloque_unido = "".join(_lineas_significativas(bloque))
        if len(bloque_unido) >= MIN_CHARS_LINEA * 2 and \
                SequenceMatcher(None, bloque_unido, sol_unida).ratio() >= UMBRAL_SIMILITUD:
            return True
    return False
