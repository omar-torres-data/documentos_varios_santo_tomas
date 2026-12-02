"""TutorPro · flujo de la aplicación (preproyecto en Streamlit).

Ejecutar desde la carpeta tutorpro:  streamlit run app.py
(modelo en la nube: requiere ANTHROPIC_API_KEY · modelo local: requiere Ollama abierto)

Este archivo solo decide QUÉ se muestra y EN QUÉ ORDEN. La lógica vive en:
  controladores/  acciones del estudiante, tareas del docente y del copiloto, estado, configuración
  ui/             componentes visuales, pestañas, configuración y ventana flotante del docente
  core/           reglas pedagógicas, temario, ejecución de código y seguridad
  llm/            todo lo del modelo de lenguaje: configuración, proveedores, prompts, memoria, agentes
  telemetria/     registro de cada llamada al modelo
  analitica/      estadísticas para evaluar al estudiante y al modelo
  data/           base de datos: conexión, esquema y repositorios
"""

import streamlit as st

from controladores import acciones, docente
from controladores.sesion import (S, actividad_activa, crear_docente, descripcion_modelo,
                                  docente_escribiendo_en_chat, docente_trabajando, modelo_listo, ocupado)
from core.temario import ACTIVIDADES
from ui import componentes as ui
from ui import configuracion, estilos, paginas, panel_docente
from utils import estado

# 1. Página y estado de la sesión
st.set_page_config(page_title="TutorPro", page_icon="🎓", layout="wide",
                   initial_sidebar_state="expanded")
estilos.aplicar()
estado.inicializar()

# 2. Modelo de lenguaje: si al elegido le falta algo (la clave, en la nube), se configura primero
if not modelo_listo():
    configuracion.pantalla_inicial()
    st.stop()

# 3. Portada y bienvenida (solo la primera vez)
if not S.nombre:
    datos = ui.portada()
    if datos:
        S.nombre, S.experiencia = datos
        st.rerun()
    st.stop()

# 4. Navegación (temario, lenguaje, nivel) y encabezado
ui.navegacion_temario(S, on_tema=acciones.elegir_tema, on_reiniciar=estado.reiniciar,
                      modelo=descripcion_modelo())
ui.encabezado(S)
actividad = actividad_activa()
docente.guardar_tarea_terminada()   # si el docente terminó (o se detuvo), su texto queda guardado

# 5. Chat del docente, fijo en la parte inferior                      (PASO 1 de 8)
pregunta = st.chat_input("🧑‍🏫 Escríbele al docente: pregunta o responde su pregunta…",
                         key="mensaje_docente", disabled=ocupado())
if pregunta and not ocupado():
    acciones.preguntar_al_docente(pregunta)                         # PASO 2 de 8

# 6. Si hay una tarea pendiente, el docente empieza en segundo plano   (PASO 3 de 8)
docente.iniciar_tarea_pendiente(crear_docente)

# 7. Barra superior fija (acción o ⏹ Detener) y ventana flotante del docente
ui.barra_herramientas(acciones.accion_principal(actividad), ocupado(),
                      extras=(panel_docente.boton_barra,),
                      al_detener=docente.detener if docente_trabajando() else None)
caja_docente = panel_docente.mostrar(S.chat, S.nombre, ACTIVIDADES[actividad],
                                     escribiendo=docente_escribiendo_en_chat())
docente.mostrar_en_chat(caja_docente)                               # PASO 8 de 8 (chat)

# 8. Pestañas de actividades (cada una con su tablero) y ⚙️ Configuración   (PASO 8 de 8, tablero)
paginas.mostrar_pestanas()
