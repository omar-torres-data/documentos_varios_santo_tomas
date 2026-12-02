"""Contrato del repositorio de usuarios y suscripciones (Fase 3).

Los servicios de usuarios/ dependen de esta interfaz, no de la base de datos. Las tablas ya
existen en data/esquema.sql; falta la implementación SQLite (o el ORM de Django).
"""

from typing import Protocol

from usuarios.modelos import Suscripcion, Usuario


class RepositorioUsuarios(Protocol):
    def guardar_usuario(self, usuario: Usuario, hash_contrasena: str) -> None: ...
    def buscar_por_correo(self, correo: str) -> tuple[Usuario, str] | None: ...   # (usuario, hash)
    def guardar_suscripcion(self, suscripcion: Suscripcion) -> None: ...
    def suscripciones_de(self, usuario_id: str) -> list[Suscripcion]: ...
