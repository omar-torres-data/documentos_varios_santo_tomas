"""Acciones del estudiante (callbacks de botones y mensajes).

Cada acción solo registra QUÉ debe pasar (encargar_al_docente deja la tarea pendiente);
la ejecución la hacen controladores.docente y controladores.practica. Las reglas pedagógicas viven en core.pedagogia.
"""

from typing import Callable

import streamlit as st

from controladores import practica
from controladores.docente import encargar_al_docente
from controladores.sesion import (S, actividad_activa, agregar_mensaje, chat_del_tema_actual,
                                  iniciar_tema, lenguaje_actual, marcar_tema_visto,
                                  programar_copiloto)
from core.pedagogia import Ejercicio
from core.temario import ACTIVIDADES


# ---------------------------------------------------------------- navegación
def elegir_tema(unidad: str, tema: str):
    if tema != S.tema:
        iniciar_tema(tema)   # el modelo empieza de cero con el tema nuevo
    S.unidad, S.tema = unidad, tema


# ---------------------------------------------------------------- docente (enseñar)
def explicar_tema():
    if encargar_al_docente("explicar", "explicar"):
        marcar_tema_visto()
        agregar_mensaje("user", f"Profe, explíqueme el tema **{S.tema}** ({S.lenguaje}).")


def resolver_problema():
    if encargar_al_docente("clase", "clase"):
        marcar_tema_visto()
        agregar_mensaje("user", f"Profe, resuelva un problema de **{S.tema}** ({S.nivel}, {S.lenguaje}) "
                                "pensando en voz alta.")


def preguntar_al_docente(pregunta: str):
    """PASO 2 de 8: mensaje escrito en el chat del docente. El modo depende de la pestaña activa.

    Al modelo nunca se le envía el tablero: solo la pregunta, el historial corto y, mientras
    practica, el enunciado del ejercicio (en texto plano, sin la solución).
    """
    actividad = actividad_activa()
    ejercicio = ""
    if actividad == "reto" and S.ejercicio.activo:
        modo, ejercicio = "practicar", S.ejercicio.enunciado   # sin solución
    elif actividad in ("explicar", "clase"):
        modo = "ensenar"     # si la respuesta es larga, el código la muestra en el tablero
    else:
        modo = "simple"      # solo chat
    if encargar_al_docente("responder", actividad, pregunta=pregunta, chat=chat_del_tema_actual(),
                           modo=modo, ejercicio=ejercicio):
        agregar_mensaje("user", pregunta)


def derivar_al_docente(tema: str):
    """El copiloto detectó un vacío conceptual: el docente lo explica, sin resolver el ejercicio."""
    pregunta = f"Profe, el copiloto me sugirió repasar: **{tema}**. ¿Me lo explicas?"
    if encargar_al_docente("responder", "reto", pregunta=pregunta, chat=chat_del_tema_actual(), modo="concepto"):
        agregar_mensaje("user", pregunta)


def ver_docente_resolver():
    """Tras varios fallos: el docente resuelve un problema PARECIDO (nunca el del estudiante)."""
    if not encargar_al_docente("clase", "clase"):
        return
    agregar_mensaje("user", f"Profe, no pude con mi ejercicio de **{S.tema}**. "
                            "¿Me muestra cómo resolver uno parecido?")
    try:
        S.actividad = ACTIVIDADES["clase"]  # lleva al estudiante a la pestaña del docente
    except Exception:
        st.toast("🧑‍🏫 Mira la pestaña **El profesor resuelve**.")


# ---------------------------------------------------------------- práctica (copiloto)
def nuevo_ejercicio():
    if encargar_al_docente("ejercicio", "reto"):
        marcar_tema_visto()
        S.ejercicio = Ejercicio()
        S.entrega = ""
        S.tableros["reto"] = ""


def _respuesta_escrita(aviso: str) -> str:
    texto = S.get("entrega", "").strip()
    if not texto:
        st.toast(aviso)
    return texto


def ejecutar_codigo():
    texto = _respuesta_escrita("✍️ Escribe tu código antes de ejecutarlo.")
    if not texto:
        return
    S.ejercicio.registrar_actividad()
    if not practica.ejecutar_entrega(texto)["ok"]:
        programar_copiloto("error_ejecucion")  # un error dispara la ayuda automática


def entregar():
    texto = _respuesta_escrita("✍️ Escribe tu respuesta antes de entregarla.")
    if not texto:
        return
    S.ejercicio.registrar_entrega(texto)
    if lenguaje_actual() == "python":
        practica.ejecutar_entrega(texto)  # el copiloto recibe la evidencia de la ejecución
    programar_copiloto("entrega")


def pedir_pista():
    programar_copiloto("pista")


def escribir_al_copiloto(mensaje: str):
    programar_copiloto("mensaje", mensaje)


# ---------------------------------------------------------------- barra superior
ACCION_PRINCIPAL: dict[str, tuple[str, Callable]] = {
    "explicar": ("💡 Explicar este tema", explicar_tema),
    "clase": ("🧑‍🏫 Resolver un problema", resolver_problema),
    "reto": ("🎯 Darme un ejercicio", nuevo_ejercicio),
}


def accion_principal(actividad: str) -> tuple[str, Callable] | None:
    """Botón de la barra superior para la pestaña activa (ninguno en Mi progreso)."""
    return ACCION_PRINCIPAL.get(actividad)
