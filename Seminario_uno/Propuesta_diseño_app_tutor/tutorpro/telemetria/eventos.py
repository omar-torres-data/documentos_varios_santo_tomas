"""Evento de telemetría: qué pasó en cada llamada al modelo de lenguaje."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from llm.configuracion.modelos import PRECIOS_USD_POR_MILLON

# Valor de `error` cuando el estudiante detiene al modelo (la llamada cuenta como ok=True:
# no es una falla, y su consumo es una estimación porque el proveedor no alcanzó a informarlo).
DETENIDA = "detenida por el estudiante"


def costo_usd(modelo: str, tokens_entrada: int, tokens_salida: int) -> float:
    """Costo estimado de una llamada según la tabla de precios (0 si el modelo no está en ella)."""
    precio_entrada, precio_salida = PRECIOS_USD_POR_MILLON.get(modelo, (0.0, 0.0))
    return (tokens_entrada * precio_entrada + tokens_salida * precio_salida) / 1_000_000


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class EventoLLM:
    agente: str                     # docente | copiloto | ejercicios
    tarea: str                      # explicar, clase, responder_ensenar, pista, entrega…
    proveedor: str
    modelo: str
    version_prompt: str
    tokens_entrada: int = 0
    tokens_salida: int = 0
    latencia_ms: int = 0
    costo_usd: float = 0.0
    ok: bool = True
    error: str | None = None
    ts: str = field(default_factory=ahora)
    # Los completa la capa de sesión antes de guardar:
    sesion_id: str | None = None
    estudiante: str | None = None   # seudónimo, nunca el nombre real (Ley 1581)

    def como_dict(self) -> dict:
        return asdict(self)
