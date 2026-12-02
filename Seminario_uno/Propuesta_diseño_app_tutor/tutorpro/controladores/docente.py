"""Tareas del DOCENTE: encargarlas, ejecutarlas en segundo plano, mostrarlas y guardarlas.

Recorrido de una pregunta (detalle en MAPA_DEL_CODIGO.md):
  PASO 1  app.py                        el estudiante escribe en el chat
  PASO 2  controladores/acciones.py     preguntar_al_docente → encargar_al_docente (pendiente)
  PASO 3  app.py → iniciar_tarea_pendiente: arranca el hilo (en curso)
  PASO 4  _generar                      llama al método del Docente que corresponde
  PASO 5  llm/agentes/docente.py        _preguntar_al_modelo arma la petición
  PASO 6  llm/proveedores/anthropic.py  la pregunta sale al modelo y llegan los trozos
  PASO 7  core/tarea_docente.py         ejecutar guarda cada trozo en tarea.texto
  PASO 8  mostrar_en_chat / mostrar_en_tablero dibujan el texto en vivo;
          guardar_tarea_terminada lo deja en el chat o en el tablero

El código decide dónde va cada respuesta (TareaDocente.destino); el modelo no sabe que
existe un tablero.
"""

from typing import Callable, Iterator

import streamlit as st

from config import settings
from controladores.sesion import S, agregar_mensaje, tema_y_lenguaje
from core.tarea_docente import DETENIDA, ERROR, FINALES, PENDIENTE, TareaDocente, ejecutar
from core.temario import ACTIVIDADES
from llm.agentes import ejercicios
from llm.agentes.docente import Docente
from utils.texto import maquina_de_escribir

AVATAR_DOCENTE = "🧑‍🏫"
REFRESCO_S = 0.3   # cada cuánto se redibuja el texto mientras el docente escribe

NOTAS_TABLERO = {
    "explicar": "✍️ Escribí la explicación en el tablero de **💡 Aprender el tema**. "
                "Responde aquí la ❓ pregunta de comprobación.",
    "clase": "✍️ Resolví el problema en el tablero de **🧑‍🏫 El profesor resuelve**, pensando en voz alta. "
             "¿Qué parte quieres que te explique mejor?",
}
ESPERA = {
    "explicar": "🧑‍🏫 El docente está preparando la explicación…",
    "clase": "🧑‍🏫 El docente está pensando el problema…",
    "ejercicio": "✍️ Preparando tu ejercicio…",
    "responder": "🧑‍🏫 El docente está pensando…",
}
NOTA_DETENIDO = "\n\n*(detenido por el estudiante)*"
EN_EL_TABLERO = "✍️ Te lo estoy explicando en el tablero…"
SALUDO_COPILOTO = ("¡Listo! Lee el ejercicio con calma. Primero entiende qué datos tienes y qué "
                   "debes obtener; luego escribe tu intento. Si te atascas, pulsa 🆘 **Pista** "
                   "o escríbeme aquí abajo.")


# ================================================================ PASO 2: encargar
def encargar_al_docente(accion: str, actividad: str, **datos) -> bool:
    """Deja una tarea pendiente. Devuelve False si el docente ya está trabajando en otra."""
    if S.tarea_docente is not None and S.tarea_docente.activa:
        st.toast("🧑‍🏫 El docente está terminando otra tarea. Espera o pulsa ⏹ Detener.")
        return False
    S.tarea_docente = TareaDocente(accion, actividad, datos)
    return True


def detener():
    """Botón ⏹ Detener: el docente deja de escribir; lo ya escrito se conserva."""
    if S.tarea_docente is not None:
        S.tarea_docente.detener()


# ================================================================ PASOS 3 y 4: generar
def iniciar_tarea_pendiente(crear_docente: Callable[[], Docente]):
    """Si hay una tarea pendiente, la arranca en segundo plano (una sola vez).

    Recibe cómo crear el docente para no armarlo en cada recarga, solo cuando hay trabajo.
    """
    tarea = S.tarea_docente
    if tarea is None or tarea.estado != PENDIENTE:
        return
    docente = crear_docente()
    if tarea.accion != "responder":
        S.tableros_tema[tarea.actividad] = tema_y_lenguaje()
    pausas = settings.VELOCIDADES[S.velocidad]   # se lee aquí: el hilo no accede a la sesión
    ejecutar(tarea, lambda t: _generar(docente, t, pausas))


def _generar(docente: Docente, tarea: TareaDocente, pausas: tuple[float, float]) -> Iterator[str]:
    """PASO 4: llama al método del docente que corresponde a la acción (corre en el hilo)."""
    if tarea.accion == "ejercicio":
        return _generar_ejercicio(docente, tarea, pausas)
    if tarea.accion == "explicar":
        trozos = docente.explicar()
    elif tarea.accion == "clase":
        trozos = docente.clase()
    elif tarea.accion == "responder":
        d = tarea.datos
        trozos = docente.responder(d["pregunta"], d["chat"], d["modo"], d.get("ejercicio", ""))
    else:
        raise ValueError(f"Acción del docente desconocida: {tarea.accion!r}")
    return maquina_de_escribir(trozos, *pausas)


def _generar_ejercicio(docente: Docente, tarea: TareaDocente, pausas) -> Iterator[str]:
    """Pide el ejercicio (con solución oculta) y escribe en vivo solo el enunciado visible."""
    datos = docente.generar_ejercicio()
    tarea.resultado = datos
    visible = ejercicios.enunciado_visible(datos, docente.perfil.color_nivel, docente.perfil.lenguaje)
    yield from maquina_de_escribir(iter([visible]), *pausas)


# ================================================================ PASO 8: mostrar
def mostrar_en_tablero(actividad: str, vacio: str):
    """Dibuja el tablero de una pestaña: en vivo si el docente está escribiendo en él."""
    tarea = S.tarea_docente
    if tarea is not None and tarea.activa and tarea.actividad == actividad:
        st.fragment(_tablero_en_vivo, run_every=REFRESCO_S)(actividad, vacio)
    else:
        st.markdown(S.tableros[actividad] or vacio)


def mostrar_en_chat(caja):
    """Dibuja en la ventana del docente la respuesta que está escribiendo (si hay una)."""
    tarea = S.tarea_docente
    if tarea is not None and tarea.activa and tarea.accion == "responder":
        with caja:
            st.fragment(_chat_en_vivo, run_every=REFRESCO_S)()


def _si_termino_recargar(tarea: TareaDocente | None):
    if tarea is None or tarea.estado in FINALES:
        st.rerun(scope="app")   # recarga toda la app: guarda el resultado y libera los botones
    tarea.latido()              # alguien sigue mirando: el docente continúa


def _tablero_en_vivo(actividad: str, vacio: str):
    tarea = S.tarea_docente
    _si_termino_recargar(tarea)
    if tarea.destino() != "tablero":
        st.markdown(S.tableros[actividad] or vacio)
    elif tarea.texto:
        st.markdown(tarea.texto + " ▌")
    else:
        st.info(ESPERA[tarea.accion])


def _chat_en_vivo():
    tarea = S.tarea_docente
    _si_termino_recargar(tarea)
    with st.chat_message("assistant", avatar=AVATAR_DOCENTE):
        if tarea.destino() == "tablero":
            st.markdown(EN_EL_TABLERO)
        elif tarea.texto:
            st.markdown(tarea.texto + " ▌")
        else:
            st.markdown(f"*{ESPERA['responder']}*")


# ================================================================ PASO 8: guardar
def guardar_tarea_terminada():
    """Si la tarea terminó (o se detuvo), guarda su texto en el chat o en el tablero."""
    tarea = S.tarea_docente
    if tarea is None or tarea.estado not in FINALES:
        return
    S.tarea_docente = None
    if tarea.accion == "ejercicio":
        _guardar_ejercicio(tarea)
        return
    texto = tarea.texto.strip()
    if tarea.estado == ERROR:
        texto += f"\n\n❌ {tarea.error}"
    elif tarea.estado == DETENIDA:
        texto += NOTA_DETENIDO
    if tarea.destino() == "tablero":
        S.tableros[tarea.actividad] = texto
        S.tableros_tema[tarea.actividad] = tema_y_lenguaje()
        nota = NOTAS_TABLERO.get(tarea.accion) or \
            f"✍️ Te lo expliqué en el tablero de **{ACTIVIDADES[tarea.actividad]}**."
        agregar_mensaje("assistant", nota if tarea.estado != DETENIDA else nota + NOTA_DETENIDO)
    else:
        agregar_mensaje("assistant", texto or "(sin respuesta)")


def _guardar_ejercicio(tarea: TareaDocente):
    datos = tarea.resultado
    if tarea.estado == ERROR or datos is None or tarea.estado == DETENIDA:
        S.tableros["reto"] = ""
        if tarea.estado == ERROR:
            st.toast(f"⚠️ {tarea.error}")
        else:
            st.toast("⏹ Cancelaste el ejercicio. Pide otro cuando quieras.")
        return
    ej = S.ejercicio
    ej.problema = tarea.texto            # el enunciado visible que se escribió en el tablero
    ej.enunciado = datos["enunciado"]
    ej.objetivo = datos["objetivo"]
    ej.entrada_ejemplo = datos["entrada_ejemplo"]
    ej.salida_esperada = datos["salida_esperada"]
    ej.solucion_referencia = datos["solucion_referencia"]  # nunca se muestra
    S.tableros["reto"] = ej.problema
    ej.ayudas.append({"rol": "copiloto", "texto": SALUDO_COPILOTO, "disparador": "inicio"})
    ej.registrar_actividad()
