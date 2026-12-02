"""Pruebas de las reglas pedagógicas y utilidades (sin llamar al modelo)."""

from core.pedagogia import Ejercicio
from utils.texto import recortar


def fallar(ej: Ejercicio):
    """Simula una entrega incorrecta revisada por el copiloto."""
    ej.registrar_entrega("x")
    nivel = ej.nivel_autorizado("entrega")
    ej.registrar_respuesta("entrega", "incorrecto", nivel)


def test_boton_pista_sube_de_uno_en_uno_hasta_tres():
    ej = Ejercicio(problema="p")
    assert [ej.nivel_autorizado("pista") for _ in range(4)] == [1, 2, 3, 3]
    assert not ej.puede_pedir_pista()


def test_intentos_fallidos_suben_el_nivel_y_ofrecen_docente():
    ej = Ejercicio(problema="p")
    fallar(ej)
    fallar(ej)
    assert ej.pistas == 2 and not ej.ofrecer_docente()
    fallar(ej)
    assert ej.fallidos == 3 and ej.pistas == 3 and ej.ofrecer_docente()


def test_error_e_inactividad_no_suben_el_nivel():
    ej = Ejercicio(problema="p")
    assert ej.nivel_autorizado("error_ejecucion") == 1 and ej.pistas == 0
    ej.registrar_respuesta("inactividad", "incompleto", 1)
    assert ej.ayuda_inactividad_dada and ej.pistas == 1


def test_inactividad_se_detecta_una_sola_vez():
    ej = Ejercicio(problema="p")
    assert ej.inactivo(ahora=ej.ultima_actividad + 10_000)
    ej.registrar_respuesta("inactividad", "incompleto", 1)
    assert not ej.inactivo(ahora=ej.ultima_actividad + 10_000)


def test_respuesta_invalida_no_penaliza():
    ej = Ejercicio(problema="p")
    ej.registrar_entrega("x")
    ej.registrar_respuesta("entrega", "incompleto", 1, valida=False)
    assert ej.fallidos == 0 and ej.pistas == 0


def test_resuelto_bloquea_pistas_y_docente():
    ej = Ejercicio(problema="p")
    for _ in range(3):
        fallar(ej)
    ej.registrar_entrega("ok")
    ej.registrar_respuesta("entrega", "correcto", 0)
    assert ej.resuelto and not ej.puede_pedir_pista() and not ej.ofrecer_docente()



def test_recortar():
    assert recortar("corto", 10) == "corto"
    assert recortar("x" * 20, 5).startswith("xxxxx")


def test_maquina_de_escribir_codigo_caracter_a_caracter():
    from utils.texto import maquina_de_escribir
    texto = "Mira esto:\n```python\nx = 1\n```\nListo"
    piezas = list(maquina_de_escribir(iter([texto]), 0, 0))
    assert "".join(piezas) == texto          # no pierde ni altera el texto
    assert "x" in piezas and "=" in piezas   # el código sale carácter por carácter
    assert "Mira " in piezas                 # el texto sale palabra por palabra
