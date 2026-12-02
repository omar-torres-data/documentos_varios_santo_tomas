"""Qué proveedor y qué modelo usa cada agente.

Hay dos formas de trabajar, y el estudiante elige en la pestaña ⚙️ Configuración:
  - En la NUBE  ("anthropic"): Claude Haiku 5.5. Requiere ANTHROPIC_API_KEY y cobra por tokens.
  - LOCAL       ("ollama"):    un modelo instalado en este equipo con Ollama. Gratis y sin internet.

Para CAMBIAR EL MODELO DE LA NUBE: edita MODELOS (o usa las variables de entorno).
Para CAMBIAR EL MODELO LOCAL POR DEFECTO: edita MODELO_LOCAL (o TUTORPRO_MODELO_LOCAL).
Para AGREGAR UN PROVEEDOR: regístralo en llm/proveedores/fabrica.py y ponlo en PROVEEDORES.
"""

import os

# Proveedores que el estudiante puede elegir en la configuración (clave → descripción)
PROVEEDORES = {
    "anthropic": "☁️ En la nube",
    "ollama": "💻 Local",
}

# Proveedor con el que arranca la app: "anthropic" | "ollama" | "simulado" (pruebas, sin costo)
PROVEEDOR = os.getenv("TUTORPRO_PROVEEDOR", "anthropic")

# ---------------------------------------------------------------- nube (Anthropic)
# Modelo por agente (cada agente puede usar uno distinto)
MODELOS = {
    "docente": os.getenv("TUTORPRO_MODELO", "claude-haiku-5-5"),
    "copiloto": os.getenv("TUTORPRO_MODELO_COPILOTO", "claude-haiku-5-5"),   # pequeño y rápido
    "ejercicios": os.getenv("TUTORPRO_MODELO_EJERCICIOS", "claude-haiku-5-5"),
}

# Esfuerzo de razonamiento (None = el valor por defecto del modelo). El razonamiento interno
# se cobra como tokens de SALIDA, la parte más cara: se usa el mínimo que da buena calidad.
# (Los modelos locales no lo usan: se les apaga el razonamiento para que respondan rápido.)
ESFUERZO = {
    "docente": None,         # explicar y resolver en el tablero
    "docente_chat": "low",   # respuestas del chat: cortas
    "copiloto": "low",       # JSON corto: menos razonamiento interno = más barato y rápido
    "ejercicios": "medium",  # debe producir una solución de referencia correcta
}

# ---------------------------------------------------------------- local (Ollama)
OLLAMA_URL = os.getenv("TUTORPRO_OLLAMA_URL", "http://localhost:11434")
# Un solo modelo local para todos los agentes (cargar varios a la vez no cabe en memoria)
MODELO_LOCAL = os.getenv("TUTORPRO_MODELO_LOCAL", "qwen3:8b")
# Los que mejor siguen las instrucciones en español y el formato JSON, de mejor a menos bueno
MODELOS_LOCALES_RECOMENDADOS = ("qwen3:8b", "qwen3:14b", "qwen2.5-coder:7b", "qwen2.5-coder:14b")

# ---------------------------------------------------------------- credenciales y precios
# Variable de entorno con la credencial de cada proveedor (None = no necesita)
CREDENCIALES = {
    "anthropic": "ANTHROPIC_API_KEY",
    "ollama": None,
    "simulado": None,
}

# Precio por millón de tokens (entrada, salida) en USD, para estimar el costo en la analítica.
# Un modelo que no está aquí (los locales) cuesta 0.
PRECIOS_USD_POR_MILLON = {
    "claude-haiku-5-5": (0.10, 0.50),
}


def requiere_credencial(proveedor: str = PROVEEDOR) -> bool:
    return CREDENCIALES.get(proveedor) is not None


def credencial(proveedor: str = PROVEEDOR) -> str:
    """Credencial del proveedor (leída del entorno). Cadena vacía si falta."""
    variable = CREDENCIALES.get(proveedor)
    if variable is None:
        return "sin-credencial"  # el proveedor no la necesita
    return os.getenv(variable, "")


def nombre_credencial(proveedor: str = PROVEEDOR) -> str:
    return CREDENCIALES.get(proveedor) or "(no requiere)"
