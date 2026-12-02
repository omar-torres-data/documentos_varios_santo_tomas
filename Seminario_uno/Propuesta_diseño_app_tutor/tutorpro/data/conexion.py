"""Conexión única a la base de datos. Crea las tablas de esquema.sql si no existen.

Hoy es SQLite (un archivo local). En la versión Django se reemplaza por el ORM;
los repositorios (data/repositorios/) aíslan al resto de la app de ese cambio.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from config import settings

ESQUEMA = Path(__file__).parent / "esquema.sql"


def conectar(ruta: Path | None = None) -> sqlite3.Connection:
    ruta = Path(ruta or settings.RUTA_DB)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(ruta)
    conexion.row_factory = sqlite3.Row
    conexion.executescript(ESQUEMA.read_text(encoding="utf-8"))
    return conexion


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def insertar(tabla: str, columnas: tuple[str, ...], datos: dict, ruta: Path | None = None):
    """Inserta una fila con las columnas indicadas (las claves desconocidas se ignoran)."""
    fila = [datos.get(c) for c in columnas]
    with conectar(ruta) as conexion:
        conexion.execute(
            f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES ({', '.join('?' for _ in columnas)})",
            fila,
        )


def consultar(sql: str, parametros: tuple = (), ruta: Path | None = None) -> list[dict]:
    with conectar(ruta) as conexion:
        return [dict(f) for f in conexion.execute(sql, parametros)]
