"""Datos de las cuentas: usuario y suscripción."""

from dataclasses import dataclass, field
from datetime import date, timedelta
import uuid

# Planes de suscripción: días de vigencia (None = sin vencimiento)
PLANES: dict[str, int | None] = {
    "gratuito": None,
    "mensual": 30,
    "curso": 120,      # duración típica de una asignatura
}


@dataclass
class Usuario:
    correo: str
    nombre: str
    seudonimo: str                       # identificador para analítica e investigación (Ley 1581)
    experiencia: str = ""
    consentimiento_version: str | None = None
    activo: bool = True
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    creado_en: date = field(default_factory=date.today)


@dataclass
class Suscripcion:
    usuario_id: str
    plan: str
    inicio: date
    fin: date | None = None              # None = sin vencimiento
    estado: str = "activa"               # activa | cancelada | suspendida
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @classmethod
    def nueva(cls, usuario_id: str, plan: str, inicio: date | None = None) -> "Suscripcion":
        """Crea una suscripción calculando su fin según el plan."""
        if plan not in PLANES:
            raise ValueError(f"Plan desconocido: {plan!r}. Planes: {', '.join(PLANES)}")
        inicio = inicio or date.today()
        dias = PLANES[plan]
        return cls(usuario_id, plan, inicio, inicio + timedelta(days=dias) if dias else None)

    def vigente(self, hoy: date | None = None) -> bool:
        """Activa y dentro de su periodo."""
        hoy = hoy or date.today()
        return self.estado == "activa" and self.inicio <= hoy and (self.fin is None or hoy <= self.fin)

    def dias_restantes(self, hoy: date | None = None) -> int | None:
        if self.fin is None:
            return None
        return max(0, (self.fin - (hoy or date.today())).days)
