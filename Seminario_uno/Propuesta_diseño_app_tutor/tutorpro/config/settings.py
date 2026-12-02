"""Configuración de la APLICACIÓN (no del modelo de lenguaje).

Lo relacionado con el modelo (proveedor, modelos, límites de tokens, historial) está en
llm/configuracion/.
"""

import os
from pathlib import Path

# Efecto "máquina de escribir": velocidad a la que el docente escribe.
# (pausa por carácter dentro del código, pausa por palabra en el texto), en segundos.
# Normal ≈ 4 palabras/s (ritmo de lectura cómodo) y código tecleado como una persona.
VELOCIDADES = {
    "🐢 Lenta": (0.10, 0.40),
    "🚶 Normal": (0.06, 0.25),
    "🐇 Rápida": (0.025, 0.10),
}
VELOCIDAD_POR_DEFECTO = "🚶 Normal"

# Reglas pedagógicas del copiloto (las aplica el código, no el prompt)
MAX_NIVEL_PISTA = 3                 # 1 orienta · 2 nombra el problema · 3 ejemplo análogo
INTENTOS_PARA_AYUDA_DOCENTE = 3     # tras N fallos se ofrece ver al docente resolver uno parecido
INACTIVIDAD_S = 180                 # sin actividad este tiempo → el copiloto ofrece ayuda (una vez)
REVISION_INACTIVIDAD_S = 30         # cada cuánto se revisa la inactividad
EJECUCION_LIMITE_S = 5              # tiempo máximo de ejecución del código del estudiante

# Persistencia (SQLite local)
RUTA_DB = Path(os.getenv("TUTORPRO_DB", Path(__file__).resolve().parent.parent / "data" / "tutorpro.db"))
