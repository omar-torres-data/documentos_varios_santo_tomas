"""Repositorio de las ayudas del copiloto (resultado pedagógico de cada interacción)."""

from pathlib import Path

from data.conexion import ahora, consultar, insertar

COLUMNAS = (
    "ts", "estudiante", "ejercicio_id", "tema", "lenguaje", "disparador", "intentos",
    "nivel_pista", "estado", "derivar_docente", "tema_docente", "json_valido",
    "fuga_bloqueada", "tokens_entrada", "tokens_salida", "latencia_ms",
)
BOOLEANOS = ("derivar_docente", "json_valido", "fuga_bloqueada")


def registrar_interaccion(datos: dict, ruta: Path | None = None) -> None:
    fila = dict(datos)
    fila["ts"] = fila.get("ts") or ahora()
    for c in BOOLEANOS:
        if fila.get(c) is not None:
            fila[c] = int(bool(fila[c]))
    insertar("interacciones_copiloto", COLUMNAS, fila, ruta)


def listar(estudiante: str | None = None, limite: int = 500, ruta: Path | None = None) -> list[dict]:
    """Interacciones más recientes primero (opcionalmente de un estudiante)."""
    if estudiante:
        return consultar("SELECT * FROM interacciones_copiloto WHERE estudiante = ? ORDER BY id DESC LIMIT ?",
                         (estudiante, limite), ruta)
    return consultar("SELECT * FROM interacciones_copiloto ORDER BY id DESC LIMIT ?", (limite,), ruta)
