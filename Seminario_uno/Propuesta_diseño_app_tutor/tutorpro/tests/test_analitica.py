"""Pruebas de las estadísticas del estudiante y del modelo (funciones puras)."""

from analitica import estudiante, modelo

INTERACCIONES = [
    # ejercicio e1: dos entregas fallidas, una pista, luego resuelto en el intento 3
    {"ts": "1", "ejercicio_id": "e1", "tema": "Variables", "disparador": "entrega", "estado": "incorrecto", "intentos": 1, "json_valido": 1},
    {"ts": "2", "ejercicio_id": "e1", "tema": "Variables", "disparador": "pista", "estado": "incompleto", "nivel_pista": 2, "json_valido": 1},
    {"ts": "3", "ejercicio_id": "e1", "tema": "Variables", "disparador": "entrega", "estado": "incorrecto", "intentos": 2, "json_valido": 0},
    {"ts": "4", "ejercicio_id": "e1", "tema": "Variables", "disparador": "entrega", "estado": "correcto", "intentos": 3, "json_valido": 1},
    # ejercicio e2: no resuelto, con derivación al docente y una fuga bloqueada
    {"ts": "5", "ejercicio_id": "e2", "tema": "Listas", "disparador": "mensaje", "estado": "bloqueado",
     "derivar_docente": 1, "fuga_bloqueada": 1, "json_valido": 1},
]

EVENTOS = [
    {"agente": "docente", "ok": 1, "latencia_ms": 3000, "tokens_entrada": 1000, "tokens_salida": 2000, "costo_usd": 0.0011},
    {"agente": "copiloto", "ok": 1, "latencia_ms": 1000, "tokens_entrada": 1500, "tokens_salida": 150, "costo_usd": 0.0002},
    {"agente": "copiloto", "ok": 0, "latencia_ms": 0, "tokens_entrada": 0, "tokens_salida": 0, "costo_usd": 0.0},
]


def test_resumen_del_estudiante():
    r = estudiante.resumen(INTERACCIONES)
    assert r["ejercicios_trabajados"] == 2 and r["ejercicios_resueltos"] == 1
    assert r["tasa_exito"] == 0.5 and r["intentos_promedio_para_resolver"] == 3
    assert r["pistas_por_nivel"] == {1: 0, 2: 1, 3: 0} and r["derivaciones_al_docente"] == 1


def test_avance_por_tema():
    filas = {f["Tema"]: f for f in estudiante.por_tema(INTERACCIONES)}
    assert filas["Variables"]["Resueltos"] == 1 and filas["Variables"]["Dominio"] == "🟡 en proceso"
    assert filas["Listas"]["Resueltos"] == 0 and filas["Listas"]["Dominio"] == "🔴 por reforzar"


def test_resumen_del_modelo():
    r = modelo.resumen(EVENTOS, INTERACCIONES)
    assert r["llamadas"] == 3 and round(r["costo_usd"], 4) == 0.0013
    assert r["latencia_mediana_ms"] == 2000 and round(r["tasa_error"], 2) == 0.33
    assert r["tasa_json_invalido"] == 0.2 and r["fugas_bloqueadas"] == 1 and r["tasa_derivacion"] == 0.2


def test_uso_por_agente():
    filas = {f["Agente"]: f for f in modelo.por_agente(EVENTOS)}
    assert filas["copiloto"]["Llamadas"] == 2 and filas["copiloto"]["Errores"] == 1
    assert filas["docente"]["Tokens salida"] == 2000


def test_sin_datos_no_falla():
    assert estudiante.resumen([])["tasa_exito"] == 0.0
    assert modelo.resumen([], [])["latencia_mediana_ms"] is None


def test_ultimas_llamadas_una_fila_por_peticion():
    from analitica.modelo import ultimas_llamadas
    eventos = [
        {"ts": "2026-11-10T20:31:39+00:00", "agente": "docente", "tarea": "clase", "tokens_entrada": 960,
         "tokens_salida": 13, "costo_usd": 0.0001025, "ok": 1, "error": "detenida por el estudiante"},
        {"ts": "2026-11-10T20:30:55+00:00", "agente": "docente", "tarea": "explicar", "tokens_entrada": 1433,
         "tokens_salida": 1482, "costo_usd": 0.0008843, "ok": 1, "error": None},
        {"ts": "2026-11-10T20:30:00+00:00", "agente": "copiloto", "tarea": "pista", "ok": 0, "error": "sin red"},
    ]
    filas = ultimas_llamadas(eventos)
    assert [f["Estado"] for f in filas] == ["⏹ detenida", "✅ completa", "❌ error: sin red"]
    assert filas[1]["Tarea"] == "explicar" and filas[1]["Tokens salida"] == 1482
    assert len(ultimas_llamadas(eventos, limite=1)) == 1
