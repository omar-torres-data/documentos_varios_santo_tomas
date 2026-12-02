"""Estilos CSS: tablero tipo pizarra."""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Caveat:wght@600&display=swap');
[class*="st-key-tablero"] {
    background: #1f3b2d;
    background-image: radial-gradient(rgba(255,255,255,.035) 1px, transparent 1px);
    background-size: 6px 6px;
    border: 12px solid #7a5230;
    border-radius: 10px;
    padding: 1.2rem 1.6rem 1.6rem 1.6rem;
    box-shadow: inset 0 0 40px rgba(0,0,0,.45), 0 6px 18px rgba(0,0,0,.25);
    min-height: 420px;
}
[class*="st-key-tablero"] p, [class*="st-key-tablero"] li, [class*="st-key-tablero"] td, [class*="st-key-tablero"] th,
[class*="st-key-tablero"] strong, [class*="st-key-tablero"] em, [class*="st-key-tablero"] span:not(pre span),
[class*="st-key-tablero"] h1, [class*="st-key-tablero"] h2, [class*="st-key-tablero"] h3, [class*="st-key-tablero"] h4 {
    color: #f3f6ef !important;
}
[class*="st-key-tablero"] h1, [class*="st-key-tablero"] h2 {
    font-family: 'Caveat', cursive; font-size: 2.1rem !important; letter-spacing: .5px;
}
[class*="st-key-tablero"] h3 { color: #ffe9a8 !important; }
[class*="st-key-tablero"] hr { border-color: rgba(255,255,255,.35); }
[class*="st-key-tablero"] th, [class*="st-key-tablero"] td { border-color: rgba(255,255,255,.3) !important; }
[class*="st-key-tablero"] p code, [class*="st-key-tablero"] li code, [class*="st-key-tablero"] td code {
    background: rgba(255,255,255,.14) !important; color: #fff6c8 !important;
}
/* Bloques de código dentro del tablero: hoja clara con resaltado de sintaxis */
[class*="st-key-tablero"] [data-testid="stCode"] pre {
    background: #fbfaf5 !important;
    border-radius: 8px;
    box-shadow: 0 3px 10px rgba(0, 0, 0, .35);
}
[class*="st-key-tablero"] pre code { color: #1f2937; font-size: .95rem; }
/* Barra superior sólida y área de scroll que empieza DEBAJO de ella */
:root { --alto-barra: 3.75rem; }
[data-testid="stHeader"] {
    height: var(--alto-barra);
    background: var(--background-color, #ffffff) !important;
    border-bottom: 1px solid rgba(49, 51, 63, .12);
    box-shadow: 0 2px 8px rgba(0, 0, 0, .05);
}
[data-testid="stMain"] {
    margin-top: var(--alto-barra);
    height: calc(100dvh - var(--alto-barra)) !important;
    max-height: calc(100dvh - var(--alto-barra));
    overflow-y: auto;
}
[data-testid="stMainBlockContainer"], .block-container { padding-top: 1.2rem !important; }
/* Botón del docente en la barra superior de la página */
[data-testid="stAppDeployButton"] { display: none !important; }
/* Barra de herramientas fija en la parte superior (acción principal + docente) */
.st-key-barra_herramientas {
    position: fixed !important; top: .5rem; right: 3.6rem; z-index: 1000001;
    width: auto !important; align-items: center; flex-wrap: nowrap;
}
.st-key-barra_herramientas button {
    border-radius: 999px; padding: .25rem 1.1rem; min-height: 2.2rem;
    font-weight: 600; white-space: nowrap;
}
.st-key-accion_principal button { box-shadow: 0 3px 10px rgba(255, 75, 75, .35); }

/* Botón "Docente" de la barra (lo controla ui/static/panel_docente.js) */
.tp-btn-docente {
    border-radius: 999px; padding: .25rem 1.1rem; min-height: 2.2rem; font: inherit;
    font-weight: 600; white-space: nowrap; cursor: pointer; color: inherit;
    background: var(--background-color, #fff); border: 1px solid rgba(49, 51, 63, .2);
}
.tp-btn-docente:hover { border-color: #ff4b4b; color: #ff4b4b; }
.tp-btn-docente .tp-ico { display: inline-block; }
.tp-btn-docente.tp-abierto { background: #ff4b4b; border-color: #ff4b4b; color: #fff; }
/* Cerrado: el botón "respira" con un halo de luz y el ícono cambia de brillo */
.tp-btn-docente.tp-cerrado { animation: halo 2.4s ease-in-out infinite; }
.tp-btn-docente.tp-cerrado .tp-ico { animation: luz 2.4s ease-in-out infinite; }
/* Con mensajes nuevos: parpadeo más rápido e intenso */
.tp-btn-docente.tp-nuevo { animation: halo-nuevo 1s ease-in-out infinite; border-color: #ff4b4b; }
.tp-btn-docente.tp-nuevo .tp-ico { animation: luz-nuevo 1s ease-in-out infinite; }
@keyframes halo {
    0%, 100% { box-shadow: 0 0 0 0 rgba(255, 193, 7, 0); }
    50%      { box-shadow: 0 0 12px 4px rgba(255, 193, 7, .75); }
}
@keyframes luz {
    0%, 100% { filter: brightness(1); transform: scale(1); }
    50%      { filter: brightness(1.4) drop-shadow(0 0 6px #fbbf24); transform: scale(1.18); }
}
@keyframes halo-nuevo {
    0%, 100% { box-shadow: 0 0 0 0 rgba(255, 75, 75, 0); transform: scale(1); }
    50%      { box-shadow: 0 0 16px 6px rgba(255, 75, 75, .8); transform: scale(1.05); }
}
@keyframes luz-nuevo {
    0%, 100% { filter: brightness(1); }
    50%      { filter: brightness(1.5) drop-shadow(0 0 8px #f97316); }
}
@media (prefers-reduced-motion: reduce) {
    .tp-btn-docente, .tp-btn-docente .tp-ico { animation: none !important; }
}

/* Ventana flotante del docente: arrastrable, minimizable, ampliable y cerrable */
.st-key-docente {
    position: fixed !important; right: 16px; bottom: 6.2rem; z-index: 1000000;
    width: min(360px, calc(100vw - 28px)) !important;
    background: var(--background-color, #ffffff);
    border: 1px solid rgba(49, 51, 63, .18); border-radius: 14px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, .25);
    padding: .25rem .65rem .55rem .65rem; gap: .2rem;
}
.st-key-docente.tp-grande { width: min(520px, calc(100vw - 28px)) !important; }
.st-key-docente.tp-oculto { display: none !important; }
.st-key-docente.tp-min .st-key-docente_mensajes { display: none !important; }
.st-key-docente.tp-arrastrando { opacity: .9; box-shadow: 0 16px 40px rgba(0, 0, 0, .35); }
.st-key-docente_mensajes { max-height: 240px; overflow-y: auto; }
.st-key-docente.tp-grande .st-key-docente_mensajes { max-height: 460px; }
.tp-cabecera {
    display: flex; align-items: center; justify-content: space-between; gap: .5rem;
    cursor: move; user-select: none; touch-action: none; padding: .15rem 0;
}
.tp-titulo { font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tp-titulo small { font-weight: 400; opacity: .6; }
.tp-controles { display: flex; gap: .1rem; flex-shrink: 0; }
.tp-controles button {
    border: none; background: transparent; color: inherit; cursor: pointer;
    font-size: 1rem; line-height: 1; padding: .25rem .45rem; border-radius: 6px;
}
.tp-controles button:hover { background: rgba(49, 51, 63, .1); }
/* Mensajes compactos dentro del docente */
.st-key-docente [data-testid="stChatMessage"] { padding: .35rem .2rem; gap: .5rem; }
.st-key-docente [data-testid="stChatMessage"] p,
.st-key-docente [data-testid="stChatMessage"] li { font-size: .88rem; line-height: 1.4; }
.st-key-docente [data-testid="stChatMessage"] h3,
.st-key-docente [data-testid="stChatMessage"] h4 { font-size: .95rem; }
.st-key-docente [data-testid="stChatMessageAvatarCustom"] { width: 1.6rem; height: 1.6rem; }
/* Ruta de navegación */
.ruta { font-size: .95rem; opacity: .8; margin-bottom: -.4rem; }
.ruta b { opacity: 1; }
/* Tabs más visibles */
button[data-baseweb="tab"] p { font-size: 1.02rem; font-weight: 600; }
</style>
"""


def aplicar():
    st.markdown(CSS, unsafe_allow_html=True)
