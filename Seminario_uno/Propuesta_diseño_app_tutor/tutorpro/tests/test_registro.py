"""Pruebas de la persistencia (repositorios sobre SQLite en un archivo temporal)."""

from data.conexion import consultar
from data.repositorios import copiloto, eventos
from telemetria.eventos import EventoLLM


def test_interacciones_del_copiloto(tmp_path):
    db = tmp_path / "prueba.db"
    copiloto.registrar_interaccion(
        {"estudiante": "a1b2c3", "ejercicio_id": "ab12", "disparador": "pista", "nivel_pista": 2,
         "estado": "incorrecto", "derivar_docente": True, "tokens_entrada": 500,
         "tokens_salida": 60, "clave_desconocida": "se ignora"}, ruta=db)
    copiloto.registrar_interaccion({"estudiante": "zz9", "estado": "correcto"}, ruta=db)

    todas = copiloto.listar(ruta=db)
    assert len(todas) == 2 and todas[0]["estudiante"] == "zz9"     # más reciente primero
    fila = copiloto.listar(estudiante="a1b2c3", ruta=db)[0]
    assert fila["nivel_pista"] == 2 and fila["derivar_docente"] == 1 and fila["ts"]


def test_eventos_de_telemetria(tmp_path):
    db = tmp_path / "prueba.db"
    evento = EventoLLM(agente="docente", tarea="explicar", proveedor="simulado", modelo="m",
                       version_prompt="abcd1234", tokens_entrada=100, tokens_salida=50,
                       costo_usd=0.001, sesion_id="s1", estudiante="a1b2c3")
    eventos.guardar(evento.como_dict(), ruta=db)
    fila = eventos.listar(estudiante="a1b2c3", ruta=db)[0]
    assert fila["agente"] == "docente" and fila["ok"] == 1 and fila["version_prompt"] == "abcd1234"


def test_el_esquema_crea_las_tablas_de_usuarios_y_trayectoria(tmp_path):
    tablas = {f["name"] for f in consultar("SELECT name FROM sqlite_master WHERE type='table'",
                                            ruta=tmp_path / "prueba.db")}
    assert {"usuarios", "suscripciones", "sesiones", "progreso_tema",
            "eventos_llm", "interacciones_copiloto"} <= tablas
