# Mapa del código de TutorPro

Guía para ubicar cada parte. Principio: **el modelo solo recibe la pregunta y responde;
el código hace el resto**: decide si la respuesta va al chat o al tablero, la guarda, le da
formato y mide su costo.

## Recorrido de una pregunta al docente (8 pasos)

Cada paso tiene un comentario `PASO n de 8` en el código.

| Paso | Dónde | Qué pasa |
|---|---|---|
| 1 | [app.py](app.py) | El estudiante escribe en el chat (`st.chat_input`). |
| 2 | [controladores/acciones.py](controladores/acciones.py) `preguntar_al_docente` | Elige el modo según la pestaña y llama a `encargar_al_docente`: la tarea queda **pendiente**. |
| 3 | [app.py](app.py) → [controladores/docente.py](controladores/docente.py) `iniciar_tarea_pendiente` | Arranca la tarea en un hilo en segundo plano: queda **en curso**. |
| 4 | [controladores/docente.py](controladores/docente.py) `_generar` | Llama al método del docente que corresponde: `explicar()`, `clase()`, `responder()` o `generar_ejercicio()`. |
| 5 | [llm/agentes/docente.py](llm/agentes/docente.py) `_preguntar_al_modelo` | Arma la petición: prompt de sistema, historial corto y tarea. **Nunca el tablero.** |
| 6 | [llm/proveedores/anthropic.py](llm/proveedores/anthropic.py) (nube) u [llm/proveedores/ollama.py](llm/proveedores/ollama.py) (local) `preguntar_en_streaming` | **Aquí se le hace la pregunta al modelo y se recibe la respuesta en streaming.** Cuál de los dos se usa lo decide la pestaña ⚙️ Configuración. |
| 7 | [core/tarea_docente.py](core/tarea_docente.py) `ejecutar` | Guarda cada trozo en `tarea.texto`. Si el estudiante pulsa ⏹ Detener, deja de pedir trozos y la conexión se corta. |
| 8 | [controladores/docente.py](controladores/docente.py) `mostrar_en_chat`, `mostrar_en_tablero` y `guardar_tarea_terminada` | Dibujan el texto en vivo. Al terminar, el texto queda guardado en el chat o en el tablero. |

Entre los pasos 5 y 6, [telemetria/proveedor_con_telemetria.py](telemetria/proveedor_con_telemetria.py)
registra cada llamada: tokens, costo, latencia, errores y llamadas detenidas.

## Generar y mostrar están separados

- **Generar:** un hilo pide la respuesta y la guarda en `S.tarea_docente.texto`.
- **Mostrar:** las pestañas solo dibujan lo guardado y se refrescan cada 0,3 s con `st.fragment`.
- **Cambiar de pestaña** recarga la página, pero no toca el hilo. La explicación no se repite: una tarea solo se ejecuta una vez.
- **Estados de una tarea:** `pendiente → en_curso → terminada | detenida | error`.
- **Destino de la respuesta:** lo decide el código en `TareaDocente.destino()`.
  - "Explicar", "Resolver" y "Ejercicio" van al tablero.
  - En el chat, una respuesta de más de 350 caracteres en modo enseñar pasa al tablero.
  - Mientras el estudiante practica, la respuesta nunca toca el tablero.

## Qué historial recibe el modelo

- **Explicar, Resolver, Ejercicio y Copiloto:** ningún historial del chat.
- **Chat del docente:** solo lo conversado **desde el último cambio de tema**. El corte lo hacen `iniciar_tema` y `chat_del_tema_actual` en [controladores/sesion.py](controladores/sesion.py). Después se aplican los topes de [llm/memoria/historial.py](llm/memoria/historial.py): 4 mensajes, 1.200 caracteres por mensaje y 1.500 tokens.
- **Al cambiar de tema** el modelo empieza de cero ("borrón y cuenta nueva"). El estudiante sigue viendo la conversación anterior, separada por una línea "📚 Nuevo tema: …".

## Carpetas

| Carpeta | Responsabilidad |
|---|---|
| `app.py` | Solo el orden en que se dibuja la página. |
| `controladores/` | Acciones del estudiante (`acciones.py`), tareas del docente (`docente.py`), práctica con el copiloto (`practica.py`), elección del modelo (`configuracion.py`) y estado de la sesión (`sesion.py`, que arma el proveedor elegido). |
| `core/` | Reglas sin interfaz: temario, pedagogía, tarea del docente, ejecución segura de código. |
| `llm/configuracion/` | Proveedores, modelos de la nube y local, esfuerzo, precios (`modelos.py`) y topes de tokens, historial y tiempos (`limites.py`). |
| `llm/proveedores/` | Contrato `ProveedorLLM` (`preguntar`, `preguntar_en_streaming` y `modelo_para`), Anthropic (nube), Ollama (local), simulado y fábrica. |
| `llm/prompts/` | Prompts en **texto plano**: `sistema/<agente>.txt` (7 bloques `[ROL]`, `[CONTEXTO]`…) y `tareas.txt`. |
| `llm/memoria/` | Historial corto que se envía al modelo. |
| `llm/agentes/` | Docente, copiloto y ejercicios: arman la petición mínima. |
| `telemetria/`, `analitica/`, `data/` | Registro de llamadas, estadísticas y base de datos. |
| `ui/` | Componentes visuales, pestañas, ⚙️ Configuración (`configuracion.py`) y ventana flotante del docente. |

## Dónde cambiar cosas frecuentes

- **Nube o local:** lo elige el estudiante en la pestaña ⚙️ Configuración ([ui/configuracion.py](ui/configuracion.py)).
- **Modelo de la nube, modelo local por defecto o recomendados:** [llm/configuracion/modelos.py](llm/configuracion/modelos.py)
  (también por variables de entorno: `TUTORPRO_PROVEEDOR`, `TUTORPRO_MODELO_LOCAL`, `TUTORPRO_OLLAMA_URL`).
- **Tokens máximos, historial:** [llm/configuracion/limites.py](llm/configuracion/limites.py).
- **Texto de un prompt:** `llm/prompts/sistema/*.txt` y [llm/prompts/tareas.txt](llm/prompts/tareas.txt). Se pueden editar sin reiniciar la app.
- **Velocidad de escritura:** `VELOCIDADES` en [config/settings.py](config/settings.py).
