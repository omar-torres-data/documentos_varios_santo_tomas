"""Pestaña ⚙️ Configuración: dónde trabaja el modelo (nube o local) y cuál.

Solo dibuja; la lógica está en controladores/configuracion.py. Los widgets guardan su valor
directamente en las claves de la sesión (llm_proveedor, llm_modelo_local, llm_clave) y lo
conservan aunque el estudiante cambie de pestaña (persist_state).
"""

import streamlit as st

from controladores import configuracion
from controladores.sesion import S, modelo_listo, proveedor_elegido
from llm.configuracion import modelos

DESCRIPCION = ("Elige quién hace de 🧑‍🏫 docente y de 🤖 copiloto. El cambio vale desde la próxima "
               "pregunta: lo que ya está escrito en los tableros y en el chat se conserva.")
NUBE = ("Claude Haiku 5.5 de Anthropic. Necesita internet y la clave de la API; cobra por tokens "
        "(el consumo aparece en 📊 Mi progreso). Es la opción de mejor calidad.")
LOCAL = ("Un modelo instalado en este equipo con Ollama. Gratis y sin internet; la velocidad "
         "depende del equipo y la calidad es menor que en la nube. ⭐ = recomendado para TutorPro.")


def mostrar(ocupado: bool):
    """Dibuja la configuración. `ocupado`: el docente o el copiloto están trabajando."""
    with st.container(key="configuracion", border=True):
        st.markdown("#### 🧠 Modelo de lenguaje")
        st.caption(DESCRIPCION)
        st.segmented_control("¿Dónde trabaja el modelo?", list(modelos.PROVEEDORES),
                             format_func=modelos.PROVEEDORES.get, key="llm_proveedor", required=True,
                             persist_state="session", disabled=ocupado,
                             on_change=configuracion.olvidar_prueba)
        if proveedor_elegido() == "ollama":
            _local(ocupado)
        else:
            _nube()
        _prueba(ocupado)
    if ocupado:
        st.caption("⏳ Espera a que el docente termine para cambiar el modelo.")


def _nube():
    st.caption(NUBE)
    st.markdown(f"**Modelo:** `{modelos.MODELOS['docente']}`")
    variable = modelos.nombre_credencial("anthropic")
    if configuracion.requiere_clave():
        st.text_input("Clave de la API de Anthropic", type="password", key="llm_clave",
                      persist_state="session", on_change=configuracion.olvidar_prueba,
                      placeholder="sk-ant-…",
                      help=f"No encontré la variable de entorno {variable}. "
                           "La clave se usa solo en esta sesión y no se guarda.")
    else:
        st.success(f"Clave tomada de la variable de entorno `{variable}`.", icon=":material/key:")


def _local(ocupado: bool):
    st.caption(LOCAL)
    lista, error = configuracion.modelos_locales()
    with st.container(horizontal=True, vertical_alignment="bottom"):
        if lista:
            st.selectbox("Modelo instalado", lista, key="llm_modelo_local", persist_state="session",
                         format_func=lambda m: f"⭐ {m}" if configuracion.es_recomendado(m) else m,
                         disabled=ocupado, on_change=configuracion.olvidar_prueba)
        st.button("Actualizar lista", icon=":material/refresh:", on_click=configuracion.actualizar_lista,
                  help="Vuelve a consultar los modelos instalados (por ejemplo, tras un «ollama pull»).")
    if error:
        st.error(error, title="Ollama no responde", icon=":material/link_off:")
    elif not lista:
        st.warning(f"Ollama está abierto pero no tiene modelos. Instala uno con "
                   f"«ollama pull {modelos.MODELO_LOCAL}» y pulsa Actualizar lista.",
                   title="No hay modelos instalados")


def _prueba(ocupado: bool):
    """Botón para comprobar que el modelo elegido responde, y su resultado."""
    if st.button("Probar el modelo", icon=":material/science:", disabled=ocupado or not modelo_listo(),
                 help="Le hace una pregunta corta al modelo elegido para comprobar que responde."):
        with st.spinner("Preguntándole al modelo… (el local puede tardar si aún no está cargado)"):
            configuracion.probar_modelo()
    resultado = S.prueba_modelo
    if resultado and resultado["ok"]:
        st.success(f"🧑‍🏫 {resultado['texto']}", title=resultado["detalle"], icon=":material/check_circle:")
    elif resultado:
        st.error(resultado["texto"], title=f"{resultado['detalle']} no respondió", icon=":material/error:")


def pantalla_inicial():
    """Se muestra en lugar de la app cuando el modelo elegido no puede trabajar (falta la clave)."""
    _, centro, _ = st.columns([1, 2, 1])
    with centro:
        st.markdown("# 🎓 TutorPro")
        st.warning("Para empezar, pega la clave de la API de Anthropic o elige el modelo 💻 Local.",
                   title="Falta configurar el modelo", icon=":material/settings:")
        mostrar(ocupado=False)
