"""Acceso único al estado de la sesión (st.session_state) y armado de los servicios del modelo.

Las demás capas no leen ni escriben claves sueltas: usan estas funciones.
"""

import hashlib
from typing import Callable

import streamlit as st

from core.temario import ACTIVIDADES, LENGUAJES, NIVELES
from data.repositorios import eventos as repositorio_eventos
from llm.agentes.docente import Docente, Perfil
from llm.configuracion import modelos
from llm.proveedores.base import ProveedorLLM
from llm.proveedores.fabrica import crear_proveedor
from telemetria.eventos import EventoLLM
from telemetria.proveedor_con_telemetria import ProveedorConTelemetria

S = st.session_state
ETIQUETA_A_ACTIVIDAD = {v: k for k, v in ACTIVIDADES.items()}


# ---------------------------------------------------------------- identidad
def seudonimo() -> str:
    """Identificador del estudiante para analítica: nunca se guarda su nombre (Ley 1581).

    Mientras no haya cuentas de usuario (Fase 3) se deriva del nombre; luego vendrá del usuario.
    """
    return hashlib.sha256(f"tutorpro:{S.nombre.strip().lower()}".encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------- servicios del modelo
def _registrador_de_eventos() -> Callable[[EventoLLM], None]:
    """Función que recibe cada llamada al modelo: acumula el consumo y la guarda.

    Captura ahora los datos de la sesión porque el docente escribe desde un hilo en segundo
    plano, y desde ese hilo no se puede leer st.session_state.
    """
    consumo, sesion_id, estudiante = S.consumo, S.sesion_id, seudonimo()

    def registrar(evento: EventoLLM):
        consumo["llamadas"] += 1
        consumo["entrada"] += evento.tokens_entrada
        consumo["salida"] += evento.tokens_salida
        consumo["costo_usd"] += evento.costo_usd
        evento.sesion_id, evento.estudiante = sesion_id, estudiante
        repositorio_eventos.guardar(evento.como_dict())
    return registrar


def proveedor_elegido() -> str:
    """'anthropic' (nube) u 'ollama' (local), según la pestaña ⚙️ Configuración."""
    return S.llm_proveedor


def credencial() -> str:
    """Clave del proveedor elegido: la del entorno o la que se pegó en la configuración."""
    return modelos.credencial(proveedor_elegido()) or S.llm_clave.strip()


def modelo_listo() -> bool:
    """True si el proveedor elegido tiene lo que necesita para trabajar (la clave, en la nube)."""
    return bool(credencial())


def proveedor_sin_telemetria() -> ProveedorLLM:
    """Proveedor elegido en la configuración, tal cual. Se arma en el hilo principal: el docente
    trabaja en otro hilo, que no puede leer st.session_state."""
    opciones = {"modelo": S.llm_modelo_local} if proveedor_elegido() == "ollama" else {}
    return crear_proveedor(nombre=proveedor_elegido(), credencial=credencial(), **opciones)


def proveedor() -> ProveedorLLM:
    """Proveedor elegido, envuelto con la telemetría."""
    return ProveedorConTelemetria(proveedor_sin_telemetria(), registrar=_registrador_de_eventos())


def descripcion_modelo() -> str:
    """Texto corto para mostrar con qué modelo se está trabajando."""
    if proveedor_elegido() == "ollama":
        return f"💻 {S.llm_modelo_local} (local)"
    return f"☁️ {modelos.MODELOS['docente']} (nube)"


def perfil() -> Perfil:
    return Perfil(S.nombre, S.experiencia, S.tema, NIVELES[S.nivel],
                  color_nivel=S.nivel[0], lenguaje=lenguaje_actual())


def crear_docente() -> Docente:
    return Docente(proveedor(), perfil())


# ---------------------------------------------------------------- estado de la navegación
def actividad_activa() -> str:
    """Clave de la pestaña activa: explicar | clase | reto | progreso."""
    return ETIQUETA_A_ACTIVIDAD.get(S.get("actividad"), "explicar")


def lenguaje_actual() -> str:
    """'natural' o 'python', según lo que eligió el estudiante."""
    return LENGUAJES[S.lenguaje]


def tema_y_lenguaje() -> str:
    return f"{S.tema} · {S.lenguaje}"


def marcar_tema_visto():
    if S.tema not in S.temas_vistos:
        S.temas_vistos.append(S.tema)


# ---------------------------------------------------------------- conversación y tareas
def agregar_mensaje(rol: str, contenido: str):
    """Agrega un mensaje a la conversación con el docente."""
    S.chat.append({"role": rol, "content": contenido})


def iniciar_tema(tema: str):
    """Borrón y cuenta nueva PARA EL MODELO: lo conversado antes ya no se le envía.

    El estudiante sigue viendo la conversación anterior; solo se marca un punto de corte
    y una línea divisoria en el chat.
    """
    if S.chat:
        agregar_mensaje("divisor", f"📚 Nuevo tema: {tema}")
    S.inicio_tema = len(S.chat)


def chat_del_tema_actual() -> list[dict]:
    """Lo único de la conversación que puede enviarse al modelo: lo dicho desde el último cambio
    de tema (después, el historial aplica sus topes de mensajes y tokens)."""
    return [m for m in S.chat[S.inicio_tema:] if m["role"] in ("user", "assistant")]


def programar_copiloto(disparador: str, mensaje: str = ""):
    """Deja un evento del copiloto pendiente; se procesa al dibujar la tarjeta del copiloto."""
    S.ejercicio.registrar_actividad()
    S.pendiente_copiloto = {"disparador": disparador, "mensaje": mensaje}


def docente_trabajando() -> bool:
    """True mientras el docente tiene una tarea pendiente o en curso."""
    return S.tarea_docente is not None and S.tarea_docente.activa


def ocupado() -> bool:
    """True mientras el docente o el copiloto están trabajando."""
    return docente_trabajando() or S.pendiente_copiloto is not None


def docente_escribiendo_en_chat() -> bool:
    return docente_trabajando() and S.tarea_docente.accion == "responder"
