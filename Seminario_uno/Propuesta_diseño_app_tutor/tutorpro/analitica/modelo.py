"""Estadísticas para evaluar al MODELO de lenguaje: costo, rapidez, confiabilidad y seguridad.

Funciones puras: reciben las filas de eventos (telemetría) y de interacciones del copiloto.
"""

from collections import defaultdict
from datetime import datetime
from statistics import median


def _percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    indice = min(len(ordenados) - 1, max(0, round(p / 100 * (len(ordenados) - 1))))
    return ordenados[indice]


def _tasa(parte: int, total: int) -> float:
    return parte / total if total else 0.0


def resumen(eventos: list[dict], interacciones: list[dict]) -> dict:
    """Indicadores globales del modelo."""
    latencias = [e["latencia_ms"] for e in eventos if e.get("ok") and e.get("latencia_ms")]
    return {
        "llamadas": len(eventos),
        "tokens_entrada": sum(e.get("tokens_entrada") or 0 for e in eventos),
        "tokens_salida": sum(e.get("tokens_salida") or 0 for e in eventos),
        "costo_usd": sum(e.get("costo_usd") or 0 for e in eventos),
        "latencia_mediana_ms": median(latencias) if latencias else None,
        "latencia_p95_ms": _percentil(latencias, 95),
        "tasa_error": _tasa(sum(not e.get("ok") for e in eventos), len(eventos)),
        # calidad del copiloto
        "tasa_json_invalido": _tasa(sum(i.get("json_valido") == 0 for i in interacciones), len(interacciones)),
        "fugas_bloqueadas": sum(bool(i.get("fuga_bloqueada")) for i in interacciones),
        "tasa_derivacion": _tasa(sum(bool(i.get("derivar_docente")) for i in interacciones), len(interacciones)),
    }


def por_agente(eventos: list[dict]) -> list[dict]:
    """Una fila por agente: llamadas, tokens, costo y latencia."""
    grupos: dict[str, list[dict]] = defaultdict(list)
    for e in eventos:
        grupos[e.get("agente") or "(desconocido)"].append(e)
    filas = []
    for agente, lista in sorted(grupos.items()):
        latencias = [e["latencia_ms"] for e in lista if e.get("ok") and e.get("latencia_ms")]
        filas.append({
            "Agente": agente,
            "Llamadas": len(lista),
            "Tokens entrada": sum(e.get("tokens_entrada") or 0 for e in lista),
            "Tokens salida": sum(e.get("tokens_salida") or 0 for e in lista),
            "Costo (USD)": round(sum(e.get("costo_usd") or 0 for e in lista), 5),
            "Latencia mediana (ms)": median(latencias) if latencias else None,
            "Errores": sum(not e.get("ok") for e in lista),
        })
    return filas


def _estado(e: dict) -> str:
    if not e.get("ok"):
        return f"❌ error: {e.get('error')}"
    return "⏹ detenida" if e.get("error") else "✅ completa"


def _hora_local(ts: str | None) -> str:
    try:
        return datetime.fromisoformat(ts).astimezone().strftime("%d/%m %H:%M:%S")
    except (TypeError, ValueError):
        return ts or ""


def ultimas_llamadas(eventos: list[dict], limite: int = 20) -> list[dict]:
    """Una fila por petición al modelo, la más reciente primero (eventos ya vienen así)."""
    return [{
        "Hora": _hora_local(e.get("ts")),
        "Agente": e.get("agente") or "",
        "Tarea": e.get("tarea") or "",
        "Tokens entrada": e.get("tokens_entrada") or 0,
        "Tokens salida": e.get("tokens_salida") or 0,
        "Costo (USD)": round(e.get("costo_usd") or 0, 6),
        "Estado": _estado(e),
    } for e in eventos[:limite]]
