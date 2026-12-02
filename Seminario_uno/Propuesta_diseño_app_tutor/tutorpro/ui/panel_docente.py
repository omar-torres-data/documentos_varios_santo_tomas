"""Ventana flotante del DOCENTE.

Python dibuja la estructura (cabecera, mensajes) y publica dos datos en la cabecera:
cuántas respuestas hay (data-total) y si el docente está escribiendo (data-pendiente).

El comportamiento visual (arrastrar, minimizar, ampliar, cerrar y abrir) lo maneja el
navegador con static/panel_docente.js: no recarga la página, así que nunca interrumpe
al docente mientras escribe.
"""

import html
from pathlib import Path

import streamlit as st

from ui.componentes import mensaje

RUTA_SCRIPT = Path(__file__).parent / "static" / "panel_docente.js"

CABECERA = """
<div class="tp-cabecera" data-total="{total}" data-pendiente="{pendiente}"
     title="Arrastra para mover · doble clic para volver a su lugar">
  <span class="tp-titulo">🧑‍🏫 Docente <small>· {contexto}</small></span>
  <span class="tp-controles">
    <button type="button" data-tp="tamano" title="Ampliar / reducir">⤢</button>
    <button type="button" data-tp="min" title="Minimizar / restaurar">–</button>
    <button type="button" data-tp="cerrar" title="Cerrar (se abre con el botón Docente de arriba)">✕</button>
  </span>
</div>
"""

BOTON_BARRA = """
<button id="tp-btn-docente" class="tp-btn-docente" type="button" title="Mostrar u ocultar al docente">
  <span class="tp-ico">🧑‍🏫</span> Docente <span class="tp-badge"></span>
</button>
"""

BIENVENIDA = ("¡Hola, **{nombre}**! 👋 Elige un tema en el **📚 Temario** y una actividad en las "
              "pestañas.\n\nPregúntame lo que quieras en la caja de abajo: si necesito plantear un "
              "problema o un algoritmo, lo escribo en el **tablero** de la pestaña activa.")


def boton_barra():
    """Botón 'Docente' de la barra superior (lo controla el navegador, sin recargar)."""
    st.html(BOTON_BARRA, width="content")


def mostrar(historial: list[dict], nombre: str, contexto: str, escribiendo: bool):
    """Dibuja la ventana y devuelve la caja de mensajes donde el docente escribe."""
    total = sum(m["role"] == "assistant" for m in historial)
    with st.container(key="docente"):
        st.html(CABECERA.format(total=total, pendiente=int(escribiendo),
                                contexto=html.escape(contexto)))
        caja = st.container(key="docente_mensajes")
        with caja:
            if not historial:
                mensaje("assistant", BIENVENIDA.format(nombre=nombre))
            for m in historial:
                mensaje(m["role"], m["content"])
    script = RUTA_SCRIPT.read_text(encoding="utf-8")  # se lee cada vez: editable sin reiniciar
    st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)
    return caja
