"""Pestaña ⚙️ Configuración: elegir el modelo de la nube o el local, y comprobar que responde.

La elección queda en el estado de la sesión (llm_proveedor, llm_modelo_local, llm_clave);
controladores/sesion.py la lee para armar el proveedor de cada llamada.
"""

import time

import streamlit as st

from controladores.sesion import S, proveedor_elegido, proveedor_sin_telemetria
from llm.configuracion import modelos
from llm.proveedores.base import ErrorLLM, Peticion
from llm.proveedores.ollama import modelos_instalados

PRUEBA_SISTEMA = "Eres un docente de programación. Responde en español, en una sola frase corta."
PRUEBA_PREGUNTA = "Saluda al estudiante."


@st.cache_data(ttl=30, show_spinner=False)
def _instalados(url: str) -> tuple[list[str], str]:
    """(modelos, error). Se guarda 30 s para no preguntarle a Ollama en cada recarga."""
    try:
        return modelos_instalados(url), ""
    except ErrorLLM as e:
        return [], str(e)


def modelos_locales() -> tuple[list[str], str]:
    """Modelos instalados en Ollama, con los recomendados primero, y el error si no está abierto.

    Si el modelo elegido ya no está instalado, se cambia por el mejor disponible."""
    instalados, error = _instalados(modelos.OLLAMA_URL)
    recomendados = [m for m in modelos.MODELOS_LOCALES_RECOMENDADOS if m in instalados]
    lista = recomendados + [m for m in instalados if m not in recomendados]
    if lista and S.llm_modelo_local not in lista:
        S.llm_modelo_local = lista[0]
    return lista, error


def actualizar_lista():
    """Botón 🔄: vuelve a preguntarle a Ollama qué modelos tiene (p. ej. tras un «ollama pull»)."""
    _instalados.clear()


def es_recomendado(modelo: str) -> bool:
    return modelo in modelos.MODELOS_LOCALES_RECOMENDADOS


def probar_modelo():
    """Botón 🧪: hace una pregunta mínima al modelo elegido y guarda el resultado para mostrarlo.

    No pasa por la telemetría: es una prueba de conexión, no parte de la clase."""
    proveedor = proveedor_sin_telemetria()
    peticion = Peticion(sistema=PRUEBA_SISTEMA, mensajes=[{"role": "user", "content": PRUEBA_PREGUNTA}],
                        max_tokens=60, modelo=proveedor.modelo_para("docente"), agente="prueba")
    inicio = time.perf_counter()
    try:
        texto, _uso = proveedor.preguntar(peticion)
        segundos = time.perf_counter() - inicio
        S.prueba_modelo = {"ok": True, "texto": texto.strip() or "(respuesta vacía)",
                           "detalle": f"{peticion.modelo} respondió en {segundos:.1f} s"}
    except ErrorLLM as e:
        S.prueba_modelo = {"ok": False, "texto": str(e), "detalle": peticion.modelo}


def olvidar_prueba():
    """Al cambiar de modelo, el resultado de la prueba anterior ya no aplica."""
    S.prueba_modelo = None


def requiere_clave() -> bool:
    """True si el proveedor elegido necesita clave y no la hay en el entorno."""
    p = proveedor_elegido()
    return modelos.requiere_credencial(p) and not modelos.credencial(p)
