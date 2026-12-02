"""Límites que controlan el costo y la latencia de cada llamada al modelo."""

# Conexión
TIMEOUT_S = 60
REINTENTOS = 2

# Modelo local (Ollama): el equipo puede tardar en cargar el modelo y en generar
TIMEOUT_LOCAL_S = 300               # espera máxima entre trozos de la respuesta
TIMEOUT_CONEXION_LOCAL_S = 5        # si Ollama no contesta en este tiempo, no está abierto
CONTEXTO_LOCAL_TOKENS = 8192        # ventana del modelo local (Ollama trae 4096: se quedaba corta)

# Tope de tokens de SALIDA por tarea. Es un techo, no el consumo: se cobra lo realmente usado.
MAX_TOKENS = {
    "explicar": 2500,
    "clase": 3000,
    "responder": 1500,   # respuesta del chat (si es una explicación larga, el código la pasa al tablero)
    "ejercicio": 3000,   # JSON con solución oculta (~1100-1350 tokens reales; con 1400 se cortaba)
    "copiloto": 1500,    # JSON corto (~110-450 tokens); la pista nivel 3 puede superar 700
}

# Historial de la conversación con el docente (llm/memoria/historial.py)
HISTORIAL_MAX_MENSAJES = 4          # ventana: solo los últimos N mensajes
HISTORIAL_MAX_CHARS_MENSAJE = 1200  # cada mensaje antiguo se recorta a este largo
HISTORIAL_PRESUPUESTO_TOKENS = 1500 # si el historial supera este tope, se descartan los más viejos
CHARS_POR_TOKEN = 3.5               # estimación para español (sin llamar a la API)

# Ejercicio enviado como dato cuando el estudiante practica (nunca el tablero)
MAX_CHARS_EJERCICIO = 800
