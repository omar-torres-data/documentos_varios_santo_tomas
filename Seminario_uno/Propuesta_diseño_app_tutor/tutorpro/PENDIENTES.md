# Pendientes de TutorPro

Registro de cambios solicitados. Todos los de esta lista quedaron resueltos el 2026-11-10;
el detalle de cómo quedó el código está en MAPA_DEL_CODIGO.md.

---

## 1. El docente reinicia la explicación al cambiar de pestaña

- **Reportado:** 2026-11-10
- **Prioridad:** alta
- **Estado:** resuelto (2026-11-10)

**Qué pasa:** el estudiante pide "Explicar este tema", el docente lo escribe bien en el
tablero, el estudiante cambia de pestaña y, al volver, el docente empieza la explicación
otra vez desde cero.

**Comportamiento esperado:** una explicación ya escrita (o en curso) nunca se repite. Al
volver a la pestaña, el tablero muestra lo que ya estaba escrito.

**Causa probable:** la escritura del docente ocurre dentro del ciclo de dibujo de la página.
Cambiar de pestaña provoca una recarga de Streamlit (`on_change="rerun"` en
`ui/paginas.py`), que interrumpe ese ciclo; la tarea pendiente puede volver a ejecutarse.
Hay que reproducirlo para confirmarlo antes de corregir.

**Solución propuesta:**
1. Separar *generar* de *mostrar*: el texto del modelo se guarda en el estado de la sesión a
   medida que llega (o en un hilo en segundo plano), y la pestaña solo dibuja lo guardado.
2. Darle a cada tarea del docente un identificador y un estado (`pendiente → en curso →
   terminada`), para que una tarea terminada o en curso nunca se ejecute dos veces.
3. Prueba automática: pedir una explicación, cambiar de pestaña y volver; verificar que hubo
   **una sola** llamada al modelo y que el tablero conserva el texto.

**Archivos involucrados:** `controladores/docente.py`, `controladores/sesion.py`,
`ui/paginas.py`.

---

## 2. Botón para detener al modelo

- **Reportado:** 2026-11-10
- **Prioridad:** alta
- **Estado:** resuelto (2026-11-10)

**Qué pasa:** mientras el docente (o el copiloto) escribe, no hay forma de detenerlo; la
única salida es cerrar toda la aplicación.

**Comportamiento esperado:** un botón **⏹ Detener** visible mientras el modelo trabaja.
Al pulsarlo, el modelo deja de escribir de inmediato, lo ya escrito se conserva con una nota
"(detenido por el estudiante)" y la aplicación queda lista para seguir.

**Solución propuesta:**
1. Botón **⏹ Detener** en la barra superior fija, que reemplaza al botón de acción mientras
   `ocupado()` es verdadero (siempre visible, aunque se haga scroll).
2. Señal de cancelación en la sesión: el generador de texto la revisa en cada trozo y, si
   está activa, corta la transmisión del proveedor (así tampoco se pagan los tokens que
   faltaban).
3. Liberar el estado "ocupado" y registrar en la telemetría que la llamada fue detenida.
4. Prueba automática: iniciar una explicación, pulsar Detener, verificar que el texto parcial
   queda en el tablero y que se puede pedir otra acción sin recargar la aplicación.

**Archivos involucrados:** `controladores/acciones.py`, `controladores/docente.py`,
`ui/componentes.py` (barra de herramientas), `llm/proveedores/base.py` (cancelación),
`telemetria/eventos.py` (estado "detenida").

**Relación con el pendiente 1:** conviene resolverlos juntos; la separación entre generar y
mostrar facilita tanto conservar el texto al cambiar de pestaña como detener al modelo.

---

## 3. Prompts en texto plano, sin Markdown

- **Reportado:** 2026-11-10
- **Prioridad:** media
- **Estado:** resuelto (2026-11-10)

**Qué pasa:** los prompts están escritos en Markdown: archivos `.md`, secciones con `## ROL`,
`## TAREA`…, viñetas con `-`, negritas `**…**` y títulos dentro de los ejemplos.

**Comportamiento esperado:** los prompts son texto plano: sin `#`, sin `**`, sin viñetas
Markdown ni bloques de código de formato. Las instrucciones se escriben como frases y
numeraciones simples (1., 2., 3.).

**Solución propuesta:**
1. Renombrar `llm/prompts/sistema/docente.md`, `copiloto.md`, `ejercicios.md` y
   `llm/prompts/tareas.md` a `.txt`.
2. Cambiar el separador de bloques y tareas de `## NOMBRE` a una línea propia en texto plano,
   por ejemplo `[ROL]`, `[CONTEXTO]`, `[EXPLICAR]`, `[RESPONDER_ENSENAR]`.
3. Ajustar los lectores: `llm/prompts/bloques.py` (expresión que detecta el bloque y ruta
   `<agente>.txt`) y `llm/prompts/tareas.py` (ruta `tareas.txt` y detección de secciones).
4. Reescribir el contenido sin marcas Markdown (viñetas, negritas, títulos de los ejemplos).
5. Pruebas: los 7 bloques se siguen leyendo, ningún prompt enviado contiene `##` ni `**`,
   y las 61 pruebas actuales siguen pasando.

**Punto a decidir:** el tablero se dibuja con Markdown (títulos, tablas, bloques de código
Python). El prompt puede ser texto plano y aun así pedirle al modelo que *responda* en
Markdown para el tablero; si también la respuesta debe ser texto plano, el tablero perderá
títulos, tablas y el resaltado del código.

**Archivos involucrados:** `llm/prompts/sistema/*`, `llm/prompts/tareas.*`,
`llm/prompts/bloques.py`, `tests/test_llm.py`.

---

## 4. Nombres claros y mapa del código

- **Reportado:** 2026-11-10
- **Prioridad:** alta
- **Estado:** resuelto (2026-11-10)

**Qué pasa:** cuesta encontrar dónde se le hace la pregunta al modelo y dónde se recibe la
respuesta en streaming (`getattr(tutor, accion)`, `_transmitir`, `pendiente`…).

**Solución propuesta:** nombres que digan lo que hacen (`preguntar` / `preguntar_en_streaming`,
`encargar_al_docente` + `S.tarea_docente`, `ejecutar_tarea_en_chat` / `en_tablero`, llamadas
explícitas en vez de `getattr`, `_preguntar_al_modelo`, `_mostrar_respuesta_en_chat_y_tablero`,
`ProveedorConTelemetria`, `consultar_copiloto`), comentarios `# PASO n de 8` en el recorrido
de una pregunta y un archivo `MAPA_DEL_CODIGO.md`. Conviene hacerlo junto con los pendientes
1 y 2.

---

## 5. El modelo solo pregunta y responde; el código hace el resto

- **Reportado:** 2026-11-10
- **Prioridad:** alta (costo)
- **Estado:** resuelto (2026-11-10)

**Principio:** el modelo recibe solo la pregunta y el contexto mínimo (tema, modo, lenguaje,
historial corto) y responde. El código decide todo lo demás.

**Cambios:**
1. No enviar nunca el tablero al modelo: quitar `<tablero>…</tablero>` de las tareas
   RESPONDER_* y el parámetro `tablero` de `Docente.responder`.
2. Quitar la marca `@@TABLERO@@` y toda instrucción sobre "chat y tablero" de los prompts.
   El destino lo decide el código según la acción (Explicar, Ver resolver y Ejercicio →
   tablero; chat → chat; respuesta del chat larga → tablero con `asegurar_tablero`).
3. Bajar costos de salida: `max_tokens` del chat más bajo y `effort: "low"` en respuestas
   cortas; historial de 8 a 4 mensajes.
4. Pruebas: ninguna petición al modelo contiene el texto del tablero ni la marca; medir el
   costo por llamada antes y después con la telemetría.

**Consecuencia aceptada:** el modelo no sabe qué hay en el tablero; si el estudiante pregunta
por un paso concreto, el docente lo vuelve a explicar.

**Relación:** se hace junto con el pendiente 3 (prompts en texto plano).

---

## 6. Documento de diseño para la versión web en Django

- **Reportado:** 2026-11-10
- **Prioridad:** alta (base de la fase Django)
- **Estado:** en curso. Etapa 1 redactada (2026-11-10):
  `TutorPro_01_Formulacion_Problema_y_Necesidades.docx`. Sigue la Etapa 2 (requerimientos).

**Pedido:** un documento general que aplique los paradigmas de un buen diseño, partiendo
del problema y llegando al producto final:
1. Formular el problema que resuelve la aplicación.
2. Formular los requerimientos del problema (base de todo el diseño).
3. Diseño conceptual y lógico.
4. Casos de uso y funcionalidades.
5. Arquitectura de la aplicación.
6. Diagramas de clase, diagramas de flujo y diagramas entidad-relación de la base de datos.
7. Listado de todas las etapas del diseño hasta el producto final.

**Insumos ya disponibles:** el prototipo en Streamlit (tutorpro/), MAPA_DEL_CODIGO.md, la
telemetría de costos medida, `TutorPro_Documento_Diseno_Desarrollo.docx` y
`Tutor_Programacion_Lenguaje_Natural_Prompts.md`.
