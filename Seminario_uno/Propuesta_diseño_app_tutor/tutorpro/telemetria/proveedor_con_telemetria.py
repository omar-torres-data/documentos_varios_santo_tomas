"""Proveedor con telemetría: registra cada llamada al modelo sin que los agentes lo sepan.

    ProveedorConTelemetria(ProveedorAnthropic(...), registrar=guardar_evento)

Cumple el mismo contrato ProveedorLLM que el proveedor que envuelve (patrón decorador) y,
además, entrega un EventoLLM por llamada a la función `registrar`: terminada, con error o
detenida por el estudiante.
"""

from typing import Callable, Iterator

from llm.configuracion import limites
from llm.proveedores.base import AlTerminar, ErrorLLM, Peticion, ProveedorLLM, Uso
from telemetria.eventos import DETENIDA, EventoLLM, costo_usd


def _estimar_tokens(texto: str) -> int:
    return int(len(texto) / limites.CHARS_POR_TOKEN)


class ProveedorConTelemetria(ProveedorLLM):
    def __init__(self, interno: ProveedorLLM, registrar: Callable[[EventoLLM], None]):
        self._interno = interno
        self._registrar_evento = registrar
        self.nombre = interno.nombre

    def modelo_para(self, agente: str) -> str:
        return self._interno.modelo_para(agente)

    def preguntar(self, peticion: Peticion) -> tuple[str, Uso]:
        try:
            texto, uso = self._interno.preguntar(peticion)
        except ErrorLLM as e:
            self._registrar(peticion, Uso(), error=str(e))
            raise
        self._registrar(peticion, uso)
        return texto, uso

    def preguntar_en_streaming(self, peticion: Peticion,
                               al_terminar: AlTerminar | None = None) -> Iterator[str]:
        recibido = []
        terminada = False

        def terminar(uso: Uso):
            nonlocal terminada
            terminada = True
            self._registrar(peticion, uso)
            if al_terminar:
                al_terminar(uso)

        try:
            for trozo in self._interno.preguntar_en_streaming(peticion, terminar):
                recibido.append(trozo)
                yield trozo
        except ErrorLLM as e:
            self._registrar(peticion, Uso(), error=str(e))
            raise
        except GeneratorExit:
            # El estudiante pulsó Detener: el proveedor no alcanzó a informar el consumo,
            # así que se estima con el texto enviado y el recibido.
            if not terminada:
                entrada = peticion.sistema + "".join(m["content"] for m in peticion.mensajes)
                self._registrar(peticion, Uso(_estimar_tokens(entrada),
                                              _estimar_tokens("".join(recibido))), error=DETENIDA)
            raise

    def _registrar(self, p: Peticion, uso: Uso, error: str | None = None):
        evento = EventoLLM(
            agente=p.agente, tarea=p.tarea, proveedor=self.nombre, modelo=p.modelo,
            version_prompt=p.version_prompt, tokens_entrada=uso.entrada, tokens_salida=uso.salida,
            latencia_ms=uso.latencia_ms, costo_usd=costo_usd(p.modelo, uso.entrada, uso.salida),
            ok=error in (None, DETENIDA), error=error,
        )
        try:
            self._registrar_evento(evento)
        except Exception:
            pass  # la telemetría nunca debe interrumpir la clase
