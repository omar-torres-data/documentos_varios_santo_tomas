"""Repositorio de los eventos de telemetría (una fila por llamada al modelo)."""

from pathlib import Path

from data.conexion import consultar, insertar

COLUMNAS = (
    "ts", "sesion_id", "estudiante", "agente", "tarea", "proveedor", "modelo", "version_prompt",
    "tokens_entrada", "tokens_salida", "latencia_ms", "costo_usd", "ok", "error",
)


def guardar(evento: dict, ruta: Path | None = None) -> None:
    fila = dict(evento)
    fila["ok"] = int(bool(fila.get("ok", True)))
    insertar("eventos_llm", COLUMNAS, fila, ruta)


def listar(estudiante: str | None = None, limite: int = 2000, ruta: Path | None = None) -> list[dict]:
    """Eventos más recientes primero (opcionalmente de un estudiante)."""
    if estudiante:
        return consultar("SELECT * FROM eventos_llm WHERE estudiante = ? ORDER BY id DESC LIMIT ?",
                         (estudiante, limite), ruta)
    return consultar("SELECT * FROM eventos_llm ORDER BY id DESC LIMIT ?", (limite,), ruta)
