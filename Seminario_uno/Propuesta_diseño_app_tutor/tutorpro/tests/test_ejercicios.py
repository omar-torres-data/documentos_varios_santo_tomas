"""Pruebas del agente de ejercicios (solución oculta) con el proveedor simulado."""

import json

import pytest

from llm.agentes import ejercicios
from llm.agentes.docente import Perfil
from llm.proveedores.base import ErrorLLM
from llm.proveedores.simulado import ProveedorSimulado

BUENO = {
    "titulo": "Promedio de dos notas", "enunciado": "Lee dos notas y muestra su promedio.",
    "objetivo": "Usar variables y operaciones", "entrada_ejemplo": "4\n3",
    "salida_esperada": "Promedio 3.5 (el modelo pudo equivocarse aquí)",
    "solucion_referencia": "a = float(input())\nb = float(input())\nprint('Promedio:', (a + b) / 2)",
}


def perfil(lenguaje: str = "python") -> Perfil:
    return Perfil("Omar", "Nunca he programado", "Variables", "básico", "🟢", lenguaje)


def test_python_verifica_la_solucion_y_usa_la_salida_real():
    ej = ejercicios.generar(ProveedorSimulado([json.dumps(BUENO)]), perfil())
    assert ej["salida_esperada"] == "Promedio: 3.5"


def test_el_sistema_usa_el_prompt_por_bloques_con_el_contexto_del_estudiante():
    proveedor = ProveedorSimulado([json.dumps(BUENO)])
    ejercicios.generar(proveedor, perfil())
    sistema = proveedor.peticiones[0].sistema
    assert "[ROL]" in sistema and "[FORMATO DE SALIDA]" in sistema
    assert "Omar" in sistema and "Variables" in sistema   # bloque CONTEXTO rellenado


def test_reintenta_si_la_solucion_de_referencia_falla():
    roto = dict(BUENO, solucion_referencia="print(no_existe)")
    ej = ejercicios.generar(ProveedorSimulado([json.dumps(roto), json.dumps(BUENO)]), perfil())
    assert ej["titulo"] == "Promedio de dos notas"


def test_falla_con_error_claro_si_nunca_es_valido():
    with pytest.raises(ErrorLLM):
        ejercicios.generar(ProveedorSimulado(["no es json", "{}"]), perfil())


def test_lenguaje_natural_no_ejecuta_y_el_enunciado_no_muestra_la_solucion():
    natural = dict(BUENO, solucion_referencia="Inicio\n  Leer a, b\n  Escribir (a+b)/2\nFin")
    ej = ejercicios.generar(ProveedorSimulado([json.dumps(natural)]), perfil("natural"))
    visible = ejercicios.enunciado_visible(ej, "🟢", "natural")
    assert "Leer a, b" not in visible and ej["titulo"] in visible
