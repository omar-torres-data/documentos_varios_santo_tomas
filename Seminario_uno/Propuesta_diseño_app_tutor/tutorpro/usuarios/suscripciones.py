"""Validación de la suscripción: ¿puede el usuario usar el tutor hoy?"""

from datetime import date

from usuarios.modelos import Suscripcion


def suscripcion_vigente(suscripciones: list[Suscripcion], hoy: date | None = None) -> Suscripcion | None:
    """La suscripción vigente que vence más tarde (None si no hay ninguna)."""
    vigentes = [s for s in suscripciones if s.vigente(hoy)]
    return max(vigentes, key=lambda s: s.fin or date.max) if vigentes else None


def puede_usar_tutor(usuario_id: str, repositorio, hoy: date | None = None) -> bool:
    """True si el usuario tiene al menos una suscripción vigente."""
    return suscripcion_vigente(repositorio.suscripciones_de(usuario_id), hoy) is not None
