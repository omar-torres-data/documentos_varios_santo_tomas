"""Estadísticas para evaluar el aprendizaje del ESTUDIANTE.

Funciones puras: reciben las filas de interacciones del copiloto y devuelven indicadores.
No dependen de Streamlit ni de la base de datos.
"""

from collections import Counter, defaultdict
from statistics import mean


def _resueltos(interacciones: list[dict]) -> dict[str, dict]:
    """Ejercicio → fila de la entrega correcta (la primera que lo resolvió)."""
    resueltos: dict[str, dict] = {}
    for i in sorted(interacciones, key=lambda f: f.get("ts") or ""):
        if i.get("disparador") == "entrega" and i.get("estado") == "correcto":
            resueltos.setdefault(i.get("ejercicio_id"), i)
    return resueltos


def resumen(interacciones: list[dict]) -> dict:
    """Indicadores generales del estudiante."""
    trabajados = {i.get("ejercicio_id") for i in interacciones if i.get("ejercicio_id")}
    resueltos = _resueltos(interacciones)
    entregas = [i for i in interacciones if i.get("disparador") == "entrega"]
    pistas = Counter(i.get("nivel_pista") for i in interacciones if i.get("disparador") == "pista")
    intentos = [r.get("intentos") or 0 for r in resueltos.values()]
    return {
        "ejercicios_trabajados": len(trabajados),
        "ejercicios_resueltos": len(resueltos),
        "tasa_exito": len(resueltos) / len(trabajados) if trabajados else 0.0,
        "entregas": len(entregas),
        "intentos_promedio_para_resolver": round(mean(intentos), 1) if intentos else None,
        "pistas_pedidas": sum(pistas.values()),
        "pistas_por_nivel": {nivel: pistas.get(nivel, 0) for nivel in (1, 2, 3)},
        "derivaciones_al_docente": sum(bool(i.get("derivar_docente")) for i in interacciones),
        "ayudas_recibidas": len(interacciones),
    }


def por_tema(interacciones: list[dict]) -> list[dict]:
    """Una fila por tema: ejercicios trabajados, resueltos, entregas y pistas."""
    temas: dict[str, dict] = defaultdict(lambda: {"trabajados": set(), "entregas": 0, "pistas": 0})
    for i in interacciones:
        t = temas[i.get("tema") or "(sin tema)"]
        if i.get("ejercicio_id"):
            t["trabajados"].add(i["ejercicio_id"])
        t["entregas"] += i.get("disparador") == "entrega"
        t["pistas"] += i.get("disparador") == "pista"
    resueltos = _resueltos(interacciones)
    filas = []
    for tema, t in temas.items():
        n_resueltos = sum(1 for e in t["trabajados"] if e in resueltos)
        filas.append({"Tema": tema, "Ejercicios": len(t["trabajados"]), "Resueltos": n_resueltos,
                      "Entregas": t["entregas"], "Pistas": t["pistas"],
                      "Dominio": "🟢 dominado" if n_resueltos >= 2 else
                                 "🟡 en proceso" if n_resueltos == 1 else "🔴 por reforzar"})
    return sorted(filas, key=lambda f: f["Tema"])
