"""Proveedor SIMULADO: responde textos predefinidos. Sirve para pruebas y demos sin costo.

Guarda cada petición recibida en `peticiones`, para que las pruebas verifiquen qué se envió.
"""

from typing import Callable, Iterator

from llm.proveedores.base import AlTerminar, ErrorLLM, Peticion, ProveedorLLM, Uso

RESPUESTA_POR_DEFECTO = "Respuesta simulada del modelo."


class ProveedorSimulado(ProveedorLLM):
    nombre = "simulado"

    def __init__(self, respuestas: list[str] | Callable[[Peticion], str] | None = None,
                 error: str | None = None, **_):
        """`respuestas`: lista (se entregan en orden) o función que decide según la petición.
        `error`: si se indica, toda llamada falla con ErrorLLM(error)."""
        self._respuestas = respuestas if respuestas is not None else [RESPUESTA_POR_DEFECTO]
        self._error = error
        self.peticiones: list[Peticion] = []

    def _siguiente(self, peticion: Peticion) -> str:
        self.peticiones.append(peticion)
        if self._error:
            raise ErrorLLM(self._error)
        if callable(self._respuestas):
            return self._respuestas(peticion)
        if len(self._respuestas) > 1:
            return self._respuestas.pop(0)
        return self._respuestas[0]

    @staticmethod
    def _uso(peticion: Peticion, texto: str) -> Uso:
        entrada = sum(len(m["content"]) for m in peticion.mensajes) + len(peticion.sistema)
        return Uso(entrada=entrada // 4, salida=len(texto) // 4, latencia_ms=1)

    def preguntar(self, peticion: Peticion) -> tuple[str, Uso]:
        texto = self._siguiente(peticion)
        return texto, self._uso(peticion, texto)

    def preguntar_en_streaming(self, peticion: Peticion, al_terminar: AlTerminar | None = None) -> Iterator[str]:
        texto = self._siguiente(peticion)
        for palabra in texto.split(" "):
            yield palabra + " "
        if al_terminar:
            al_terminar(self._uso(peticion, texto))
