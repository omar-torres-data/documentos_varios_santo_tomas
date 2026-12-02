"""Pendientes 1, 2 y 5: la tarea del docente corre una sola vez, se puede detener y el
código (no el modelo) decide si su texto va al chat o al tablero."""

import time

from core.tarea_docente import (DETENIDA, EN_CURSO, ERROR, PENDIENTE, TERMINADA,
                                UMBRAL_EXPLICACION, TareaDocente, ejecutar)


def palabras(n: int, pausa: float = 0.0):
    for i in range(n):
        if pausa:
            time.sleep(pausa)
        yield f"p{i} "


def test_la_tarea_guarda_todo_el_texto_y_termina():
    tarea = TareaDocente("explicar", "explicar")
    ejecutar(tarea, lambda t: palabras(5), en_segundo_plano=False)
    assert tarea.estado == TERMINADA and tarea.texto == "p0 p1 p2 p3 p4 "


def test_una_tarea_nunca_se_ejecuta_dos_veces():
    llamadas = []

    def generar(t):
        llamadas.append(1)
        return palabras(2)

    tarea = TareaDocente("explicar", "explicar")
    ejecutar(tarea, generar, en_segundo_plano=False)
    ejecutar(tarea, generar, en_segundo_plano=False)   # p. ej. al volver a la pestaña
    assert len(llamadas) == 1


def test_detener_corta_la_transmision_y_conserva_lo_escrito():
    cerrado = []

    def generar(t):
        try:
            yield from palabras(200, pausa=0.01)
        finally:
            cerrado.append(True)          # el proveedor se entera y corta la conexión

    tarea = TareaDocente("clase", "clase")
    ejecutar(tarea, generar)
    time.sleep(0.1)
    assert tarea.estado == EN_CURSO
    tarea.detener()
    tarea.esperar(2)
    assert tarea.estado == DETENIDA and cerrado
    assert 0 < len(tarea.texto.split()) < 200


def test_detener_antes_de_empezar():
    tarea = TareaDocente("explicar", "explicar")
    tarea.detener()
    ejecutar(tarea, lambda t: palabras(3), en_segundo_plano=False)
    assert tarea.estado == DETENIDA and tarea.texto == ""


def test_un_error_queda_en_la_tarea_sin_romper_la_app():
    def generar(t):
        yield "hola "
        raise RuntimeError("sin red")

    tarea = TareaDocente("explicar", "explicar")
    ejecutar(tarea, generar, en_segundo_plano=False)
    assert tarea.estado == ERROR and tarea.error == "sin red" and tarea.texto == "hola "


def test_el_codigo_decide_el_destino():
    assert TareaDocente("explicar", "explicar").destino() == "tablero"
    assert TareaDocente("ejercicio", "reto").destino() == "tablero"
    corta = TareaDocente("responder", "explicar", {"modo": "ensenar"}, texto="¡Exacto!")
    assert corta.destino() == "chat"
    larga = TareaDocente("responder", "explicar", {"modo": "ensenar"},
                         texto="x" * (UMBRAL_EXPLICACION + 1))
    assert larga.destino() == "tablero"
    practica = TareaDocente("responder", "reto", {"modo": "practicar"},
                            texto="x" * (UMBRAL_EXPLICACION + 1))
    assert practica.destino() == "chat"           # mientras practica, nunca toca el tablero
    assert TareaDocente("explicar", "explicar").estado == PENDIENTE


def test_si_nadie_mira_la_pantalla_la_tarea_se_detiene_sola():
    tarea = TareaDocente("explicar", "explicar")
    ejecutar(tarea, lambda t: palabras(500, pausa=0.01), abandono_s=0.1)   # nadie llama a latido()
    tarea.esperar(5)
    assert tarea.estado == DETENIDA and len(tarea.texto.split()) < 500
