"""Funciones de texto: recortes, JSON del modelo y efecto de máquina de escribir."""

import json
import re
import time
from typing import Iterator


def extraer_json(texto: str) -> dict | None:
    """Obtiene el objeto JSON de una respuesta del modelo, aunque venga con texto o en ```."""
    if not texto:
        return None
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin <= inicio:
        return None
    try:
        datos = json.loads(texto[inicio:fin + 1])
    except json.JSONDecodeError:
        return None
    return datos if isinstance(datos, dict) else None


def maquina_de_escribir(trozos: Iterator[str], pausa_codigo: float,
                        pausa_texto: float) -> Iterator[str]:
    """Re-emite el texto como si se escribiera en vivo.

    - Dentro de bloques de código (entre ```): carácter por carácter.
    - Fuera de ellos: palabra por palabra.
    """
    en_codigo, comillas, palabra = False, 0, ""
    for trozo in trozos:
        for c in trozo:
            # Detecta las cercas ``` que abren o cierran un bloque de código
            if c == "`":
                comillas += 1
            else:
                if comillas >= 3:
                    en_codigo = not en_codigo
                comillas = 0
            if en_codigo and c != "`":
                if palabra:
                    yield palabra
                    palabra = ""
                yield c
                if pausa_codigo:
                    time.sleep(pausa_codigo)
                continue
            palabra += c
            if c in " \n":
                yield palabra
                palabra = ""
                if pausa_texto:
                    time.sleep(pausa_texto)
    if palabra:
        yield palabra


def recortar(texto: str, max_chars: int) -> str:
    """Recorta un texto largo conservando el inicio."""
    if not texto or len(texto) <= max_chars:
        return texto
    return texto[:max_chars].rstrip() + " …[recortado]"
