"""Historial de la conversación con el docente, en un tamaño óptimo.

Cada mensaje del historial se reenvía al modelo en cada llamada y se paga. El gestor aplica,
en orden, estas reglas (configurables en llm/configuracion/limites.py):
  1. Ventana: solo los últimos N mensajes.
  2. Recorte: cada mensaje largo se acorta (las explicaciones completas ya están en el tablero).
  3. Formato válido: roles alternados, empieza en 'user' y termina en 'assistant'.
  4. Presupuesto: si aún supera el tope de tokens, descarta los turnos más viejos.
"""

from dataclasses import dataclass

from llm.configuracion import limites
from utils.texto import recortar


@dataclass(frozen=True)
class PoliticaHistorial:
    max_mensajes: int = limites.HISTORIAL_MAX_MENSAJES
    max_chars_mensaje: int = limites.HISTORIAL_MAX_CHARS_MENSAJE
    presupuesto_tokens: int = limites.HISTORIAL_PRESUPUESTO_TOKENS
    chars_por_token: float = limites.CHARS_POR_TOKEN


class GestorHistorial:
    def __init__(self, politica: PoliticaHistorial | None = None):
        self.politica = politica or PoliticaHistorial()

    def estimar_tokens(self, mensajes: list[dict]) -> int:
        """Estimación rápida (sin llamar a la API) de los tokens de una lista de mensajes."""
        return int(sum(len(m["content"]) for m in mensajes) / self.politica.chars_por_token)

    def preparar(self, chat: list[dict]) -> list[dict]:
        """Convierte la conversación completa en el historial que se envía al modelo."""
        p = self.politica
        mensajes = self._alternar(
            {"role": m["role"], "content": recortar(m["content"], p.max_chars_mensaje)}
            for m in chat[-p.max_mensajes:]
        )
        while mensajes and self.estimar_tokens(mensajes) > p.presupuesto_tokens:
            mensajes = self._alternar(mensajes[2:])  # descarta el turno más viejo (pregunta + respuesta)
        return mensajes

    @staticmethod
    def _alternar(mensajes) -> list[dict]:
        """Une mensajes seguidos del mismo rol, empieza en 'user' y termina en 'assistant'
        (el mensaje nuevo que se agregará después será 'user')."""
        salida: list[dict] = []
        for m in mensajes:
            if salida and salida[-1]["role"] == m["role"]:
                salida[-1] = {"role": m["role"], "content": salida[-1]["content"] + "\n\n" + m["content"]}
            else:
                salida.append(dict(m))
        while salida and salida[0]["role"] != "user":
            salida.pop(0)
        if salida and salida[-1]["role"] == "user":
            salida.pop()
        return salida
