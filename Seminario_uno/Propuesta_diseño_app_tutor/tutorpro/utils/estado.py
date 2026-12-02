"""Estado de la sesión de Streamlit."""

import copy
import uuid

import streamlit as st

from core.pedagogia import Ejercicio
from core.temario import EXPERIENCIAS, TEMARIO
from llm.configuracion import modelos

_INICIAL = {
    "nombre": "",
    "experiencia": EXPERIENCIAS[0],
    "unidad": next(iter(TEMARIO)),
    "tema": TEMARIO[next(iter(TEMARIO))][0],
    "chat": [],              # [{"role": "user"|"assistant"|"divisor", "content": str}]
    "inicio_tema": 0,        # posición del chat donde empezó el tema actual (corte para el modelo)
    "tableros": {"explicar": "", "clase": "", "reto": ""},   # un tablero por actividad
    "tableros_tema": {"explicar": "", "clase": "", "reto": ""},
    "ejercicio": None,       # Ejercicio | None
    "temas_vistos": [],
    "tarea_docente": None,   # TareaDocente (core/tarea_docente.py) | None
    "pendiente_copiloto": None,  # evento del copiloto por procesar
    "consumo": None,
    "sesion_id": None,       # identifica la sesión en la telemetría
    # Modelo de lenguaje (pestaña ⚙️ Configuración)
    "llm_proveedor": modelos.PROVEEDOR,      # "anthropic" (nube) | "ollama" (local)
    "llm_modelo_local": modelos.MODELO_LOCAL,
    "llm_clave": "",         # clave de la nube pegada a mano (solo si falta la variable de entorno)
    "prueba_modelo": None,   # resultado del botón 🧪 Probar el modelo
}

# Lo que "Nueva sesión" conserva: quién es el estudiante, dónde iba y qué modelo eligió
_CONSERVAR = ("nombre", "experiencia", "unidad", "tema", "llm_proveedor", "llm_modelo_local", "llm_clave")


def _consumo_vacio() -> dict:
    return {"llamadas": 0, "entrada": 0, "salida": 0, "costo_usd": 0.0}


def inicializar():
    for clave, valor in _INICIAL.items():
        if clave not in st.session_state:
            st.session_state[clave] = copy.deepcopy(valor)
    if st.session_state.consumo is None:
        st.session_state.consumo = _consumo_vacio()
    if st.session_state.ejercicio is None:
        st.session_state.ejercicio = Ejercicio()
    if st.session_state.sesion_id is None:
        st.session_state.sesion_id = uuid.uuid4().hex
    return st.session_state


def reiniciar():
    """Nueva sesión conservando el nombre y la experiencia del estudiante."""
    s = st.session_state
    conservar = {k: s[k] for k in _CONSERVAR}
    for clave, valor in _INICIAL.items():
        s[clave] = copy.deepcopy(valor)
    s.update(conservar)
    s.consumo = _consumo_vacio()
    s.ejercicio = Ejercicio()
    s.sesion_id = uuid.uuid4().hex
