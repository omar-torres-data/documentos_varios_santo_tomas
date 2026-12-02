"""Proveedor Anthropic (Claude). Es el ÚNICO archivo de la app que importa el SDK `anthropic`."""

import time
from functools import lru_cache
from typing import Iterator

import anthropic

from llm.configuracion import limites
from llm.proveedores.base import AlTerminar, ErrorLLM, Peticion, ProveedorLLM, Uso


@lru_cache(maxsize=4)
def _cliente(api_key: str) -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=api_key, timeout=limites.TIMEOUT_S,
                               max_retries=limites.REINTENTOS)


def _traducir_error(e: Exception) -> ErrorLLM:
    """Convierte los errores del SDK en mensajes claros para el estudiante."""
    if isinstance(e, anthropic.AuthenticationError):
        return ErrorLLM("La clave de la API no es válida. Revisa la variable ANTHROPIC_API_KEY.")
    if isinstance(e, anthropic.RateLimitError):
        return ErrorLLM("Hay muchas solicitudes en este momento; intenta en unos segundos.")
    return ErrorLLM(f"No pude comunicarme con el modelo ({type(e).__name__}). Intenta de nuevo.")


class ProveedorAnthropic(ProveedorLLM):
    nombre = "anthropic"

    def __init__(self, api_key: str):
        self._api_key = api_key

    def _parametros(self, p: Peticion) -> dict:
        parametros = {"model": p.modelo, "max_tokens": p.max_tokens,
                      "system": p.sistema, "messages": p.mensajes}
        if p.esfuerzo:
            parametros["output_config"] = {"effort": p.esfuerzo}
        return parametros

    def preguntar(self, peticion: Peticion) -> tuple[str, Uso]:
        inicio = time.perf_counter()
        try:
            # PASO 6 de 8 (respuesta completa): aquí se hace la pregunta al modelo
            r = _cliente(self._api_key).messages.create(**self._parametros(peticion))
        except anthropic.APIError as e:
            raise _traducir_error(e) from e
        texto = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        return texto, Uso(r.usage.input_tokens, r.usage.output_tokens,
                          int((time.perf_counter() - inicio) * 1000))

    def preguntar_en_streaming(self, peticion: Peticion, al_terminar: AlTerminar | None = None) -> Iterator[str]:
        # Latencia = espera hasta el PRIMER texto (lo que el estudiante siente). No se mide hasta
        # el final porque el texto se consume a velocidad de escritura humana.
        inicio = time.perf_counter()
        latencia_ms = 0
        try:
            # PASO 6 de 8: aquí se hace la pregunta al modelo y se reciben los trozos de la respuesta
            with _cliente(self._api_key).messages.stream(**self._parametros(peticion)) as stream:
                for trozo in stream.text_stream:   # si el consumidor se detiene, el `with` cierra la conexión
                    if not latencia_ms:
                        latencia_ms = int((time.perf_counter() - inicio) * 1000) or 1
                    yield trozo
                u = stream.get_final_message().usage
        except anthropic.APIError as e:
            raise _traducir_error(e) from e
        if al_terminar:
            al_terminar(Uso(u.input_tokens, u.output_tokens, latencia_ms))
