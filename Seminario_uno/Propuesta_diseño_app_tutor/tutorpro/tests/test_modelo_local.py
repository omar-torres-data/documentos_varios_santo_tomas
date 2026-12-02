"""Pruebas del modelo local (Ollama) y de la pestaña ⚙️ Configuración.
Ninguna llama a Ollama de verdad: se reemplazan las peticiones HTTP."""

import json
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

from config import settings
from controladores import sesion
from core.temario import ACTIVIDADES
from llm.agentes.docente import Docente, Perfil
from llm.configuracion import modelos
from llm.proveedores import ollama
from llm.proveedores.base import ErrorLLM, Peticion
from llm.proveedores.fabrica import crear_proveedor
from llm.proveedores.simulado import ProveedorSimulado

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PERFIL = Perfil("Omar", "Nunca he programado", "Variables", "básico", "🟢", "python")


class RespuestaFalsa:
    """Imita requests.Response lo justo para el proveedor."""

    def __init__(self, datos=None, lineas=(), status=200):
        self._datos, self._lineas, self.status_code = datos or {}, lineas, status
        self.ok, self.text = status < 400, json.dumps(datos or {})

    def json(self):
        return self._datos

    def iter_lines(self):
        yield from (json.dumps(x).encode() for x in self._lineas)

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(self.status_code)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture
def post(monkeypatch):
    """Guarda lo que se envía a Ollama y devuelve la respuesta que se le indique."""
    llamadas = []

    def preparar(respuesta):
        def falso(url, json=None, **_):
            llamadas.append({"url": url, "cuerpo": json})
            if isinstance(respuesta, Exception):
                raise respuesta
            return respuesta
        monkeypatch.setattr(ollama.requests, "post", falso)
        return llamadas
    return preparar


def peticion(**cambios) -> Peticion:
    datos = dict(sistema="Eres docente.", mensajes=[{"role": "user", "content": "Hola"}],
                 max_tokens=100, modelo="qwen3:8b", esfuerzo="low")
    return Peticion(**(datos | cambios))


# ---------------------------------------------------------------- proveedor
def test_la_fabrica_crea_el_proveedor_local_con_el_modelo_elegido():
    p = crear_proveedor("ollama", modelo="qwen2.5-coder:7b")
    assert p.nombre == "ollama"
    assert {p.modelo_para(a) for a in ("docente", "copiloto", "ejercicios")} == {"qwen2.5-coder:7b"}


def test_la_nube_usa_los_modelos_de_la_configuracion():
    assert crear_proveedor("anthropic", "clave").modelo_para("docente") == modelos.MODELOS["docente"]


def test_respuesta_completa_y_lo_que_se_envia(post):
    llamadas = post(RespuestaFalsa({"message": {"content": "¡Hola!"}, "prompt_eval_count": 12,
                                    "eval_count": 3}))
    texto, uso = ollama.ProveedorOllama("qwen3:8b").preguntar(peticion())
    assert texto == "¡Hola!" and (uso.entrada, uso.salida) == (12, 3)
    cuerpo = llamadas[0]["cuerpo"]
    assert llamadas[0]["url"].endswith("/api/chat")
    assert cuerpo["messages"][0] == {"role": "system", "content": "Eres docente."}
    assert cuerpo["think"] is False                      # sin razonamiento: responde rápido
    assert cuerpo["options"]["num_predict"] == 100


def test_streaming_entrega_los_trozos_y_el_consumo(post):
    post(RespuestaFalsa(lineas=[{"message": {"content": "Una "}}, {"message": {"content": "variable"}},
                                {"done": True, "prompt_eval_count": 20, "eval_count": 2}]))
    usos = []
    trozos = list(ollama.ProveedorOllama().preguntar_en_streaming(peticion(), usos.append))
    assert "".join(trozos) == "Una variable"
    assert (usos[0].entrada, usos[0].salida) == (20, 2)


def test_ollama_cerrado_da_un_mensaje_claro(post):
    post(requests.ConnectionError("rechazada"))
    with pytest.raises(ErrorLLM, match="No encuentro Ollama"):
        ollama.ProveedorOllama().preguntar(peticion())


def test_modelo_no_instalado_dice_como_instalarlo(post):
    post(RespuestaFalsa({"error": "model not found"}, status=404))
    with pytest.raises(ErrorLLM, match="ollama pull qwen3:8b"):
        ollama.ProveedorOllama().preguntar(peticion())


def test_el_docente_usa_el_modelo_local(post):
    llamadas = post(RespuestaFalsa(lineas=[{"message": {"content": "Hola"}}, {"done": True}]))
    docente = Docente(crear_proveedor("ollama", modelo="qwen3:14b"), PERFIL)
    assert "".join(docente.explicar()) == "Hola"
    assert llamadas[0]["cuerpo"]["model"] == "qwen3:14b"


# ---------------------------------------------------------------- app y configuración
@pytest.fixture
def app(monkeypatch, tmp_path):
    """La app con la elección de proveedor real, pero sin red: el proveedor creado es simulado."""
    creados = []

    def crear(**kwargs):
        creados.append(kwargs)
        return ProveedorSimulado(["Hola"])
    monkeypatch.setattr(sesion, "crear_proveedor", crear)
    monkeypatch.setattr(ollama, "modelos_instalados", lambda *_: ["phi3:latest", "qwen3:8b"])
    monkeypatch.setattr(settings, "RUTA_DB", tmp_path / "prueba.db")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return creados


def abrir(**estado) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["nombre"] = "Ana"
    for clave, valor in estado.items():
        at.session_state[clave] = valor
    return at.run()


def test_sin_clave_en_la_nube_se_pide_configurar_el_modelo(app):
    at = abrir(llm_proveedor="anthropic")
    assert any("Falta configurar el modelo" in w.proto.title for w in at.warning)
    assert at.text_input(key="llm_clave")
    assert not at.tabs                                    # la app no arranca sin modelo


def test_con_el_modelo_local_no_se_necesita_clave(app):
    at = abrir(llm_proveedor="ollama", actividad=ACTIVIDADES["configuracion"])
    assert not at.exception and at.tabs
    assert at.selectbox(key="llm_modelo_local").options[0] == "⭐ qwen3:8b"   # recomendados primero
    assert any("qwen3:8b (local)" in c.value for c in at.sidebar.caption)   # se ve qué modelo trabaja


def test_probar_el_modelo_usa_el_proveedor_elegido(app):
    at = abrir(llm_proveedor="ollama", llm_modelo_local="phi3:latest",
               actividad=ACTIVIDADES["configuracion"])
    next(b for b in at.button if b.label == "Probar el modelo").click().run()
    assert app[-1] == {"nombre": "ollama", "credencial": "sin-credencial", "modelo": "phi3:latest"}
    assert at.session_state["prueba_modelo"]["ok"]
