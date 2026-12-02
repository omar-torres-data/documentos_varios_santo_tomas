"""Datos del histórico PERMANENTE del estudiante (largo plazo).

No confundir con llm/memoria/: aquel es la conversación de la sesión que se envía al modelo
(corta, porque cuesta); este es el registro de su avance, que se guarda y NO se envía al modelo.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class SesionEstudio:
    id: str
    estudiante: str                      # seudónimo
    inicio: str = field(default_factory=_ahora)
    fin: str | None = None


@dataclass
class ProgresoTema:
    estudiante: str                      # seudónimo
    tema: str
    visto: bool = False
    ejercicios_intentados: int = 0
    ejercicios_resueltos: int = 0
    actualizado: str = field(default_factory=_ahora)

    @property
    def dominio(self) -> str:
        if self.ejercicios_resueltos >= 2:
            return "dominado"
        if self.ejercicios_resueltos == 1 or self.visto:
            return "en proceso"
        return "pendiente"
