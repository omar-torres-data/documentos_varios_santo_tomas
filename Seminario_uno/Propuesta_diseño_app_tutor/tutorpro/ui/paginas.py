"""Pestañas de actividades. Cada página dibuja su contenido y delega la lógica a los controladores."""

import streamlit as st

from analitica import estudiante as analitica_estudiante
from analitica import modelo as analitica_modelo
from config import settings
from controladores import acciones, docente, practica
from controladores.sesion import S, actividad_activa, ocupado, programar_copiloto
from core.temario import ACTIVIDADES
from ui import componentes as ui
from ui import configuracion as ui_configuracion

DESCRIPCIONES = {
    "explicar": "El docente explica el tema desde el concepto hasta la solución. "
                "Pulsa **💡 Explicar este tema** en la barra superior.",
    "clase": "El docente plantea un problema y lo convierte en algoritmo, pensando en voz alta. "
             "Pulsa **🧑‍🏫 Resolver un problema** en la barra superior.",
    "reto": "Tú resuelves el ejercicio y el 🤖 **Copiloto** te acompaña con pistas graduales, "
            "sin darte la solución. Pulsa **🎯 Darme un ejercicio** en la barra superior.",
}


def mostrar_pestanas():
    """Dibuja las pestañas. Cambiar de pestaña solo redibuja: no repite al docente."""
    aprender, clase, practicar, progreso, configuracion = st.tabs(
        list(ACTIVIDADES.values()), key="actividad", on_change="rerun")
    with aprender:
        _pagina_con_tablero("explicar")
    with clase:
        _pagina_con_tablero("clase")
    with practicar:
        _pagina_practicar()
    with progreso:
        if progreso.open is not False:   # consulta la base de datos solo si la pestaña está abierta
            _pagina_progreso()
    with configuracion:
        if configuracion.open is not False:   # consulta a Ollama solo si la pestaña está abierta
            ui_configuracion.mostrar(ocupado())


# ---------------------------------------------------------------- páginas
def _pagina_con_tablero(actividad: str):
    ui.descripcion_actividad(DESCRIPCIONES[actividad])
    _tablero(actividad)


def _pagina_practicar():
    ui.descripcion_actividad(DESCRIPCIONES["reto"])
    _tablero("reto")
    ej = S.ejercicio
    if ej.activo:
        col_respuesta, col_copiloto = st.columns([1.35, 1], gap="medium")
        with col_respuesta:
            ui.zona_entrega(ej, S.lenguaje, ocupado(), acciones.entregar,
                            acciones.ejecutar_codigo, acciones.pedir_pista)
        with col_copiloto:
            _tarjeta_copiloto()
        _vigilar_inactividad()


def _pagina_progreso():
    """Calcula las estadísticas (analitica/) con lo guardado y las muestra."""
    interacciones = practica.interacciones_del_estudiante()
    eventos = practica.eventos_del_estudiante()
    ui.progreso(S,
                estudiante=analitica_estudiante.resumen(interacciones),
                temas=analitica_estudiante.por_tema(interacciones),
                modelo=analitica_modelo.resumen(eventos, interacciones),
                agentes=analitica_modelo.por_agente(eventos),
                llamadas=analitica_modelo.ultimas_llamadas(eventos))


# ---------------------------------------------------------------- piezas
def _tablero(actividad: str):
    """Pizarra de la actividad: muestra lo guardado, o en vivo lo que el docente está escribiendo."""
    with ui.tablero(actividad, S.tableros_tema[actividad]):
        docente.mostrar_en_tablero(actividad, ui.TABLERO_VACIO[actividad])


def _tarjeta_copiloto():
    """Copiloto integrado en la vista del ejercicio."""
    ej = S.ejercicio
    with st.container(key="tarjeta_copiloto", border=True):
        ui.encabezado_copiloto()
        caja = st.container(height=330, border=False)
        with caja:
            ui.mensajes_copiloto(ej.ayudas, ocupado(), acciones.derivar_al_docente)
        if ej.ofrecer_docente():
            st.button("🧑‍🏫 Ver al docente resolver uno parecido", width="stretch",
                      on_click=acciones.ver_docente_resolver, disabled=ocupado())
        mensaje = st.chat_input("Pregúntale al copiloto sobre tu ejercicio…", key="mensaje_copiloto",
                                disabled=ocupado() or ej.resuelto)
        if mensaje and not ocupado():
            acciones.escribir_al_copiloto(mensaje)
        if S.pendiente_copiloto:
            with caja:
                if S.pendiente_copiloto["mensaje"]:
                    ui.mensaje("user", S.pendiente_copiloto["mensaje"])
                with st.spinner("🤖 El copiloto está pensando…"):
                    aviso = practica.procesar_evento()
            if aviso:
                st.toast(aviso)
            st.rerun()


@st.fragment(run_every=settings.REVISION_INACTIVIDAD_S)
def _vigilar_inactividad():
    """Si el estudiante lleva un rato sin actividad, el copiloto ofrece un empujón (una vez)."""
    if not ocupado() and actividad_activa() == "reto" and S.ejercicio.inactivo():
        programar_copiloto("inactividad")
        st.rerun(scope="app")
