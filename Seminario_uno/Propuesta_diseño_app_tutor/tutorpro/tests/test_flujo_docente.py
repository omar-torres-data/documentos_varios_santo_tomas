"""Prueba de la app completa (AppTest, sin modelo real):
pendiente 1: cambiar de pestaña no repite la explicación;
pendiente 2: el botón ⏹ Detener conserva lo escrito y deja la app lista;
pendiente 5: el modelo nunca recibe el tablero."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from config import settings
from controladores import sesion
from core.temario import ACTIVIDADES
from llm.configuracion import modelos
from llm.proveedores.simulado import ProveedorSimulado

APP = str(Path(__file__).resolve().parent.parent / "app.py")
EXPLICACION = "## Variables\n\n💡 Una variable es como una caja con etiqueta. " + "Más detalle. " * 30


@pytest.fixture
def proveedor(monkeypatch, tmp_path):
    simulado = ProveedorSimulado([EXPLICACION])
    monkeypatch.setattr(modelos, "credencial", lambda *a: "clave-de-prueba")
    monkeypatch.setattr(sesion, "crear_proveedor", lambda **_: simulado)
    monkeypatch.setattr(settings, "RUTA_DB", tmp_path / "prueba.db")
    return simulado


def abrir_app(velocidad: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["nombre"] = "Ana"
    at.session_state["velocidad"] = velocidad
    return at.run()


def esperar_al_docente(at: AppTest):
    tarea = at.session_state["tarea_docente"]
    if tarea is not None:
        tarea.esperar(20)
    return at.run()


def test_cambiar_de_pestana_no_repite_la_explicacion(proveedor):
    at = abrir_app("🐇 Rápida")
    at.button(key="accion_principal").click().run()          # 💡 Explicar este tema
    at.session_state["actividad"] = ACTIVIDADES["clase"]     # se va a otra pestaña…
    at.run()
    at.session_state["actividad"] = ACTIVIDADES["explicar"]  # …y vuelve
    at = esperar_al_docente(at)
    at.run()
    assert len(proveedor.peticiones) == 1                    # una sola llamada al modelo
    assert at.session_state["tableros"]["explicar"].startswith("## Variables")
    assert at.session_state["tarea_docente"] is None


def test_detener_conserva_lo_escrito_y_libera_la_app(proveedor):
    at = abrir_app("🐢 Lenta")
    at.button(key="accion_principal").click().run()
    assert at.button(key="detener_docente")                  # aparece ⏹ Detener
    at.button(key="detener_docente").click().run()
    at = esperar_al_docente(at)
    tablero = at.session_state["tableros"]["explicar"]
    assert "(detenido por el estudiante)" in tablero
    assert len(tablero) < len(EXPLICACION)
    assert not at.button(key="accion_principal").disabled   # lista para otra acción


def test_el_modelo_no_recibe_el_tablero(proveedor):
    at = abrir_app("🐇 Rápida")
    at.button(key="accion_principal").click().run()
    at = esperar_al_docente(at)
    at.chat_input(key="mensaje_docente").set_value("¿Qué es una etiqueta?").run()
    at = esperar_al_docente(at)
    pregunta = proveedor.peticiones[-1]
    enviado = pregunta.sistema + "".join(m["content"] for m in pregunta.mensajes)
    assert "caja con etiqueta. Más detalle." not in enviado   # el texto del tablero no viaja
    assert "<tablero>" not in enviado and "@@" not in enviado


def test_al_cambiar_de_tema_el_modelo_empieza_de_cero(proveedor):
    from core.temario import TEMARIO
    unidad = next(iter(TEMARIO))
    at = abrir_app("🐇 Rápida")
    at.chat_input(key="mensaje_docente").set_value("¿Un algoritmo siempre termina?").run()
    at = esperar_al_docente(at)
    at.chat_input(key="mensaje_docente").set_value("¿Una receta es un algoritmo?").run()
    at = esperar_al_docente(at)
    assert len(proveedor.peticiones[-1].mensajes) > 1           # mismo tema: lleva historial

    nuevo = TEMARIO[unidad][1]
    at.button(key=f"nav::{unidad}::{nuevo}").click().run()       # cambia de tema
    at.chat_input(key="mensaje_docente").set_value("¿Qué es una entrada?").run()
    at = esperar_al_docente(at)
    peticion = proveedor.peticiones[-1]
    assert len(peticion.mensajes) == 1                           # sin historial del tema viejo
    assert "receta" not in "".join(m["content"] for m in peticion.mensajes)
    assert nuevo in peticion.sistema                              # el contexto ya es el tema nuevo
    chat = at.session_state["chat"]
    assert any(m["role"] == "divisor" and nuevo in m["content"] for m in chat)   # el estudiante lo ve
    assert any("receta" in m["content"] for m in chat)          # la conversación vieja sigue visible
