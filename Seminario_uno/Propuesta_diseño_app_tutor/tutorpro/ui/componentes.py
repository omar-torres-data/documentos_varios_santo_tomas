"""Componentes visuales. No llaman al modelo: reciben datos y callbacks."""

from typing import Callable

import streamlit as st

from config import settings
from core.pedagogia import Ejercicio
from core.temario import EXPERIENCIAS, LENGUAJES, NIVELES, TEMARIO

AVATAR = {"assistant": "🧑‍🏫", "user": "🧑‍🎓", "copiloto": "🤖"}

CREDITOS = """
| 📋 Créditos | |
|---|---|
| 👤 **Diseño** | Omar Alberto Torres |
| 📘 **Programa** | Maestría en Análisis de Datos y Sistemas Inteligentes |
| 🏛️ **Institución** | Universidad Santo Tomás |
| 🧩 **Base** | Set de prompts modular TutorPro v1.2 |
"""

TABLERO_VACIO = {
    "explicar": "## Tablero listo\n\nPulsa **💡 Explicar este tema** y el profesor escribirá aquí la explicación: "
                "💡 idea → 🧩 pseudocódigo → 🐍 Python → 🔍 prueba de escritorio.",
    "clase": "## Tablero listo\n\nPulsa **🧑‍🏫 Resolver un problema** y el profesor planteará un problema y lo "
             "convertirá en algoritmo aquí, pensando en voz alta:\n\n"
             "🔵 **Entender** → 🗺️ **Planear** → 🧩 **Pseudocódigo** → 🐍 **Python** → 🔍 **Probar**",
    "reto": "## Tablero listo\n\nPulsa **🎯 Darme un ejercicio** en la barra superior. Tú lo resuelves "
            "y el 🤖 **Copiloto** te acompaña con pistas, sin darte la solución.",
}


# ---------------------------------------------------------------- acceso
def portada() -> tuple[str, str] | None:
    """Créditos y bienvenida. Devuelve (nombre, experiencia) al enviar el formulario."""
    _, centro, _ = st.columns([1, 2, 1])
    with centro:
        st.markdown("# 🎓 TutorPro\n### Aprende a programar desde el lenguaje natural")
        st.divider()
        st.markdown(CREDITOS)
        st.divider()
        st.markdown("### 👋 Bienvenida")
        with st.form("bienvenida"):
            nombre = st.text_input("Antes de empezar, **¿cómo te llamas?**", max_chars=40)
            experiencia = st.radio("¿Has programado alguna vez?", EXPERIENCIAS)
            if st.form_submit_button("Empezar ▶️", type="primary"):
                if nombre.strip():
                    return nombre.strip().split()[0].capitalize(), experiencia
                st.warning("✍️ Escribe tu nombre para empezar.")
    return None


# ---------------------------------------------------------------- navegación
def navegacion_temario(s, on_tema: Callable, on_reiniciar: Callable, modelo: str = ""):
    """Barra de navegación lateral: temario por unidades, nivel y sesión."""
    with st.sidebar:
        st.markdown(f"## 🎓 TutorPro\n👋 Hola, **{s.nombre}**")
        st.markdown("### 📚 Temario")
        st.caption("Elige el tema que quieres estudiar")
        for unidad, temas in TEMARIO.items():
            with st.expander(unidad, expanded=unidad == s.unidad):
                for tema in temas:
                    actual = unidad == s.unidad and tema == s.tema
                    marca = "▶" if actual else ("🟢" if tema in s.temas_vistos else "⚪")
                    st.button(
                        f"{marca} {tema}", key=f"nav::{unidad}::{tema}",
                        type="primary" if actual else "tertiary",
                        width="stretch", on_click=on_tema, args=(unidad, tema),
                    )
        st.divider()
        st.radio("🧩 ¿En qué lenguaje quieres trabajar?", list(LENGUAJES), key="lenguaje",
                 help="Todo el contenido (explicaciones, problemas, revisiones y soluciones) "
                      "se mostrará solo en el lenguaje que elijas.")
        st.radio("🎚️ Nivel de los problemas", list(NIVELES), key="nivel")
        st.radio("✍️ Velocidad de escritura del profesor", list(settings.VELOCIDADES),
                 index=list(settings.VELOCIDADES).index(settings.VELOCIDAD_POR_DEFECTO),
                 key="velocidad", horizontal=True)
        st.divider()
        if modelo:
            st.caption(f"🧠 Modelo: {modelo} · cámbialo en ⚙️ Configuración")
        st.button("🔄 Nueva sesión", width="stretch", on_click=on_reiniciar)


def encabezado(s):
    """Ruta de navegación: Unidad › Tema · Nivel."""
    st.markdown(
        f'<p class="ruta">{s.unidad} › <b>{s.tema}</b> · {s.nivel} · {s.lenguaje}</p>',
        unsafe_allow_html=True,
    )
    st.markdown(f"## {s.tema}")


# ---------------------------------------------------------------- actividades
def descripcion_actividad(descripcion: str):
    st.caption(descripcion)


def barra_herramientas(accion: tuple[str, Callable] | None, ocupado: bool,
                       extras: tuple[Callable, ...] = (), al_detener: Callable | None = None):
    """Barra fija en la parte superior: acción de la pestaña activa + botones extra.

    Mientras el docente escribe (`al_detener` no es None), la acción se reemplaza por el
    botón ⏹ Detener. `extras` son funciones que dibujan más botones (p. ej. el del docente);
    así la barra no depende de quién los provee.
    """
    with st.container(key="barra_herramientas", horizontal=True, gap="small", wrap=False,
                      vertical_alignment="center", width="content"):
        if al_detener:
            st.button("⏹ Detener", key="detener_docente", type="secondary", on_click=al_detener,
                      help="El docente deja de escribir; lo ya escrito se conserva.")
        elif accion:
            etiqueta, on_click = accion
            st.button(etiqueta, key="accion_principal", type="primary",
                      on_click=on_click, disabled=ocupado)
        for dibujar in extras:
            dibujar()


def tablero(actividad: str, tema_escrito: str):
    """Contenedor con estilo de pizarra, propio de cada actividad."""
    if tema_escrito:
        st.caption(f"🧑‍🏫 Tablero del profesor · tema: {tema_escrito}")
    else:
        st.caption("🧑‍🏫 Tablero del profesor")
    return st.container(key=f"tablero_{actividad}")


PLACEHOLDER_ENTREGA = {
    "natural": "1. Entender: tengo ... y debo obtener ...\n2. Pasos en palabras: ...\n\n"
               "Pseudocódigo:\nInicio\n    Leer ...\nFin",
    "python": "# Entender: tengo ... y debo obtener ...\n# Plan: ...\n\n"
              "dato = input(\"...\")\nprint(...)",
}


def zona_entrega(ej: Ejercicio, lenguaje_etiqueta: str, ocupado: bool, on_entregar: Callable,
                 on_ejecutar: Callable, on_pista: Callable):
    """Área de trabajo del estudiante: respuesta, ejecución, entrega y pista."""
    es_python = LENGUAJES[lenguaje_etiqueta] == "python"
    with st.container(border=True):
        st.markdown(f"##### ✍️ Tu respuesta · {lenguaje_etiqueta}")
        st.text_area("Tu solución", key="entrega", height=240, label_visibility="collapsed",
                     placeholder=PLACEHOLDER_ENTREGA[LENGUAJES[lenguaje_etiqueta]],
                     on_change=ej.registrar_actividad, disabled=ej.resuelto)
        columnas = st.columns(3 if es_python else 2)
        if es_python:
            columnas[0].button("▶️ Ejecutar", width="stretch", on_click=on_ejecutar,
                               disabled=ocupado or ej.resuelto,
                               help="Ejecuta tu código con la entrada de ejemplo.")
        columnas[-2].button("📤 Entregar", type="primary", width="stretch",
                            on_click=on_entregar, disabled=ocupado or ej.resuelto,
                            help="El copiloto revisa tu respuesta.")
        columnas[-1].button(f"🆘 Pista ({ej.pistas}/{settings.MAX_NIVEL_PISTA})",
                            width="stretch", on_click=on_pista,
                            disabled=ocupado or not ej.puede_pedir_pista())
        resultado_ejecucion(ej)
        estado = "🏆 ¡Resuelto!" if ej.resuelto else "En progreso"
        st.caption(f"Intentos: {ej.intentos} · Fallidos: {ej.fallidos} · "
                   f"Nivel de pista: {ej.pistas}/{settings.MAX_NIVEL_PISTA} · {estado}")


def resultado_ejecucion(ej: Ejercicio):
    r = ej.ultima_ejecucion
    if not r:
        return
    if r["ok"]:
        st.markdown("**Salida de tu programa:**")
        st.code(r["salida"] or "(sin salida)", language="text")
        if r.get("coincide"):
            st.success("✅ Tu salida coincide con la salida esperada.")
        else:
            st.warning("Tu salida todavía no coincide con la salida esperada.")
    else:
        st.error(f"⚠️ {r['error_tipo']}: {r['error_mensaje']}")


# ---------------------------------------------------------------- copiloto
ICONO_ESTADO = {"correcto": "🟢", "incorrecto": "🔴", "incompleto": "🟡", "bloqueado": "🟣", None: "🔵"}
NOMBRE_DISPARADOR = {
    "pista": "pediste una pista", "entrega": "revisión de tu entrega",
    "error_ejecucion": "error al ejecutar", "inactividad": "te vi pensativo",
    "mensaje": "respuesta a tu mensaje", "inicio": "inicio",
}


def encabezado_copiloto():
    st.markdown("##### 🤖 Copiloto")
    st.caption("Te acompaño en este ejercicio: no te daré la solución, pero sí el siguiente paso.")


def mensajes_copiloto(ayudas: list[dict], ocupado: bool, on_derivar: Callable):
    for i, a in enumerate(ayudas):
        if a["rol"] == "estudiante":
            with st.chat_message("user", avatar=AVATAR["user"]):
                st.markdown(a["texto"])
            continue
        with st.chat_message("assistant", avatar=AVATAR["copiloto"]):
            if a.get("disparador") != "inicio":
                nivel = f" · pista {a['nivel']}/{settings.MAX_NIVEL_PISTA}" if a.get("nivel") else ""
                st.caption(f"{ICONO_ESTADO.get(a.get('estado'), '🔵')} {a.get('estado') or ''}"
                           f"{nivel} · {NOMBRE_DISPARADOR.get(a.get('disparador'), '')}")
            st.markdown(a["texto"])
            if a.get("derivar"):
                st.button(f"🧑‍🏫 Preguntar al docente: {a['tema_docente']}", key=f"derivar_{i}",
                          on_click=on_derivar, args=(a["tema_docente"],), disabled=ocupado)


def consumo_del_modelo(consumo: dict, llamadas: list[dict]):
    """Gasto en tokens: totales de la sesión y una fila por cada petición al modelo."""
    st.subheader("🤖 Consumo del modelo", divider="gray")
    with st.container(horizontal=True):
        st.metric("Peticiones en esta sesión", consumo["llamadas"], border=True)
        st.metric("Tokens de entrada", f"{consumo['entrada']:,}", border=True)
        st.metric("Tokens de salida", f"{consumo['salida']:,}", border=True)
        st.metric("Costo estimado", f"USD {consumo['costo_usd']:.4f}", border=True)
    if llamadas:
        st.caption("Últimas peticiones (la más reciente arriba). Cada una se registra cuando el "
                   "docente termina de escribir.")
        st.dataframe(llamadas, hide_index=True, alt="Detalle de cada petición al modelo")
    else:
        st.info("Aún no hay peticiones registradas. Se anotan cuando el docente termina de escribir.",
                icon=":material/info:")


def progreso(s, estudiante: dict, temas: list[dict], modelo: dict, agentes: list[dict],
             llamadas: list[dict]):
    """Pestaña Mi progreso: consumo del modelo, avance del temario y aprendizaje del estudiante.

    Recibe las estadísticas ya calculadas (analitica/); aquí solo se muestran.
    """
    total = sum(len(t) for t in TEMARIO.values())
    vistos = len(s.temas_vistos)

    consumo_del_modelo(s.consumo, llamadas)

    st.subheader("Mi avance", divider="gray")
    st.progress(vistos / total, text=f"Temario: {vistos} de {total} temas vistos")
    with st.container(horizontal=True):
        st.metric("Ejercicios trabajados", estudiante["ejercicios_trabajados"], border=True)
        st.metric("Ejercicios resueltos", estudiante["ejercicios_resueltos"], border=True)
        st.metric("Tasa de éxito", f"{estudiante['tasa_exito']:.0%}", border=True)
        st.metric("Intentos para resolver", estudiante["intentos_promedio_para_resolver"] or "—",
                  border=True, help="Promedio de entregas hasta resolver un ejercicio.")
        st.metric("Pistas pedidas", estudiante["pistas_pedidas"], border=True)
        st.metric("Derivaciones al docente", estudiante["derivaciones_al_docente"], border=True)
    if temas:
        st.dataframe(temas, hide_index=True, alt="Avance por tema")
    else:
        st.info("Aún no hay ejercicios registrados. Ve a 🎯 Practicar y pide un ejercicio.",
                icon=":material/info:")
    with st.expander("Ver estado de todos los temas del temario"):
        st.dataframe(
            [{"Unidad": u, "Tema": t, "Estado": "🟢 visto" if t in s.temas_vistos else "⚪ pendiente"}
             for u, lista in TEMARIO.items() for t in lista],
            hide_index=True, alt="Estado de todos los temas",
        )

    with st.expander("🤖 Desempeño del modelo, histórico (para el docente e investigación)"):
        with st.container(horizontal=True):
            st.metric("Llamadas al modelo", modelo["llamadas"], border=True)
            st.metric("Costo estimado", f"USD {modelo['costo_usd']:.4f}", border=True)
            st.metric("Latencia mediana", f"{modelo['latencia_mediana_ms'] or 0:,.0f} ms", border=True)
            st.metric("Latencia p95", f"{modelo['latencia_p95_ms'] or 0:,.0f} ms", border=True)
            st.metric("Errores", f"{modelo['tasa_error']:.0%}", border=True)
            st.metric("JSON inválidos (copiloto)", f"{modelo['tasa_json_invalido']:.0%}", border=True)
            st.metric("Fugas de solución bloqueadas", modelo["fugas_bloqueadas"], border=True)
        if agentes:
            st.dataframe(agentes, hide_index=True, alt="Uso del modelo por agente")


# ---------------------------------------------------------------- mensajes
def mensaje(rol: str, contenido: str):
    if rol == "divisor":   # cambio de tema: línea divisoria, no es un mensaje
        st.caption(f"──────  {contenido}  ──────")
        return
    with st.chat_message(rol, avatar=AVATAR[rol]):
        st.markdown(contenido)
