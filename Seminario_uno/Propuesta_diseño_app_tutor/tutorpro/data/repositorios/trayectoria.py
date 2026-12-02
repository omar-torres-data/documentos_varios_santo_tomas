"""Contrato del repositorio del histórico del estudiante (Fase 3).

Las tablas `sesiones` y `progreso_tema` ya existen en data/esquema.sql.
"""

from typing import Protocol

from trayectoria.modelos import ProgresoTema, SesionEstudio


class RepositorioTrayectoria(Protocol):
    def guardar_sesion(self, sesion: SesionEstudio) -> None: ...
    def guardar_progreso(self, progreso: ProgresoTema) -> None: ...
    def progreso_de(self, seudonimo: str) -> list[ProgresoTema]: ...
