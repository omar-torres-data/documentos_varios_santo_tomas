"""Proveedor LOCAL: un modelo instalado en este equipo con Ollama (https://ollama.com).

Habla con la API HTTP de Ollama (/api/chat). Es el ÚNICO archivo de la app que conoce Ollama.
Un solo modelo atiende a todos los agentes (docente, copiloto y ejercicios).

Decisiones para que el modelo local sea rápido:
  - Se apaga el razonamiento interno ("think": false): los qwen3 piensan por defecto y tardan mucho.
  - El `esfuerzo` de la petición no se usa (es propio de Claude).
  - Se amplía la ventana de contexto (limites.CONTEXTO_LOCAL_TOKENS).
"""

import json
import time
from typing import Iterator

import requests

from llm.configuracion import limites, modelos
from llm.proveedores.base import AlTerminar, ErrorLLM, Peticion, ProveedorLLM, Uso


def _timeout() -> tuple[float, float]:
    return limites.TIMEOUT_CONEXION_LOCAL_S, limites.TIMEOUT_LOCAL_S


def _error_de_conexion(url: str) -> ErrorLLM:
    return ErrorLLM(f"No encuentro Ollama en {url}. Ábrelo (o ejecuta «ollama serve») e intenta de nuevo.")


def _error_de_respuesta(r: requests.Response, modelo: str) -> ErrorLLM:
    """Traduce una respuesta de error de Ollama en un mensaje claro."""
    try:
        detalle = r.json().get("error", "")
    except ValueError:
        detalle = r.text
    if r.status_code == 404:
        return ErrorLLM(f"El modelo {modelo} no está instalado en Ollama. Instálalo con «ollama pull {modelo}».")
    return ErrorLLM(f"El modelo local respondió con un error: {detalle or r.status_code}.")


def modelos_instalados(url: str = modelos.OLLAMA_URL) -> list[str]:
    """Nombres de los modelos que tiene Ollama. Lanza ErrorLLM si Ollama no está abierto."""
    try:
        r = requests.get(f"{url}/api/tags", timeout=limites.TIMEOUT_CONEXION_LOCAL_S)
        r.raise_for_status()
    except requests.RequestException as e:
        raise _error_de_conexion(url) from e
    return sorted(m["name"] for m in r.json().get("models", []))


class ProveedorOllama(ProveedorLLM):
    nombre = "ollama"

    def __init__(self, modelo: str = modelos.MODELO_LOCAL, url: str = modelos.OLLAMA_URL):
        self._modelo = modelo
        self._url = url.rstrip("/")

    def modelo_para(self, agente: str) -> str:
        return self._modelo

    def _cuerpo(self, p: Peticion, stream: bool) -> dict:
        return {
            "model": p.modelo,
            "messages": [{"role": "system", "content": p.sistema}] + p.mensajes,
            "stream": stream,
            "think": False,
            "options": {"num_predict": p.max_tokens, "num_ctx": limites.CONTEXTO_LOCAL_TOKENS},
        }

    def _enviar(self, p: Peticion, stream: bool) -> requests.Response:
        try:
            r = requests.post(f"{self._url}/api/chat", json=self._cuerpo(p, stream),
                              stream=stream, timeout=_timeout())
        except requests.Timeout as e:
            raise ErrorLLM("El modelo local tardó demasiado en responder. Intenta de nuevo "
                           "o elige un modelo más pequeño en ⚙️ Configuración.") from e
        except requests.RequestException as e:
            raise _error_de_conexion(self._url) from e
        if not r.ok:
            raise _error_de_respuesta(r, p.modelo)
        return r

    @staticmethod
    def _uso(datos: dict, latencia_ms: int) -> Uso:
        return Uso(datos.get("prompt_eval_count", 0), datos.get("eval_count", 0), latencia_ms)

    def preguntar(self, peticion: Peticion) -> tuple[str, Uso]:
        inicio = time.perf_counter()
        # PASO 6 de 8 (respuesta completa): aquí se hace la pregunta al modelo local
        datos = self._enviar(peticion, stream=False).json()
        if "error" in datos:
            raise ErrorLLM(f"El modelo local respondió con un error: {datos['error']}.")
        texto = datos.get("message", {}).get("content", "")
        return texto, self._uso(datos, int((time.perf_counter() - inicio) * 1000))

    def preguntar_en_streaming(self, peticion: Peticion, al_terminar: AlTerminar | None = None) -> Iterator[str]:
        # Latencia = espera hasta el PRIMER texto (incluye cargar el modelo si no estaba en memoria)
        inicio = time.perf_counter()
        latencia_ms = 0
        final: dict = {}
        # PASO 6 de 8: aquí se hace la pregunta al modelo local y se reciben los trozos
        with self._enviar(peticion, stream=True) as r:   # si el consumidor se detiene, se cierra la conexión
            try:
                for linea in r.iter_lines():
                    if not linea:
                        continue
                    datos = json.loads(linea)
                    if "error" in datos:
                        raise ErrorLLM(f"El modelo local respondió con un error: {datos['error']}.")
                    trozo = datos.get("message", {}).get("content", "")
                    if trozo:
                        if not latencia_ms:
                            latencia_ms = int((time.perf_counter() - inicio) * 1000) or 1
                        yield trozo
                    if datos.get("done"):
                        final = datos
            except requests.RequestException as e:
                raise ErrorLLM("Se cortó la conexión con el modelo local. Intenta de nuevo.") from e
        if al_terminar:
            al_terminar(self._uso(final, latencia_ms))
