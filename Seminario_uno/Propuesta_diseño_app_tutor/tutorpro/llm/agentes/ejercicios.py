"""Agente de EJERCICIOS: crea ejercicios de práctica con solución de referencia OCULTA.

El modelo devuelve JSON; el código valida los campos y, en Python, EJECUTA la solución
de referencia con la entrada de ejemplo: si falla se pide otro ejercicio, y la salida
esperada que ve el estudiante es la salida real de la solución (no la que dijo el modelo).
"""

from config import settings
from core.ejecutor import ejecutar_python
from llm.configuracion import limites, modelos
from llm.prompts import bloques
from llm.prompts.lenguajes import LENGUAJES
from llm.prompts.tareas import tarea
from llm.proveedores.base import ErrorLLM, Peticion, ProveedorLLM
from utils.texto import extraer_json

AGENTE = "ejercicios"
CAMPOS = ("titulo", "enunciado", "objetivo", "entrada_ejemplo", "salida_esperada", "solucion_referencia")


def generar(proveedor: ProveedorLLM, perfil, intentos: int = 2) -> dict:
    """Devuelve un dict con CAMPOS. Lanza ErrorLLM si no logra un ejercicio válido."""
    prompt = bloques.cargar(AGENTE)
    peticion = Peticion(
        sistema=prompt.renderizar(**perfil.contexto()),
        mensajes=[{"role": "user", "content": tarea("EJERCICIO", perfil.lenguaje,
                                                    tema=perfil.tema, nivel=perfil.nivel)}],
        max_tokens=limites.MAX_TOKENS["ejercicio"], modelo=proveedor.modelo_para(AGENTE),
        esfuerzo=modelos.ESFUERZO[AGENTE], agente=AGENTE, tarea="ejercicio",
        version_prompt=prompt.version,
    )
    for _ in range(intentos):
        texto, _uso = proveedor.preguntar(peticion)
        ejercicio = _validar(extraer_json(texto), perfil.lenguaje)
        if ejercicio:
            return ejercicio
    raise ErrorLLM("No pude preparar un ejercicio válido. Intenta de nuevo.")


def _validar(datos: dict | None, lenguaje: str) -> dict | None:
    """Exige todos los campos; en Python verifica que la solución funcione de verdad."""
    if not datos or any(not str(datos.get(c) or "").strip() for c in CAMPOS):
        return None
    ejercicio = {c: str(datos[c]).strip() for c in CAMPOS}
    if lenguaje == "python":
        prueba = ejecutar_python(ejercicio["solucion_referencia"], ejercicio["entrada_ejemplo"],
                                 settings.EJECUCION_LIMITE_S)
        if not prueba.ok or not prueba.salida.strip():
            return None  # la solución de referencia no funciona
        ejercicio["salida_esperada"] = prueba.salida.strip()
    return ejercicio


def enunciado_visible(ejercicio: dict, color: str, lenguaje: str) -> str:
    """Markdown que se muestra en el tablero (sin la solución)."""
    return (
        f"## 🎯 {ejercicio['titulo']} {color}\n\n"
        f"📋 **Enunciado:** {ejercicio['enunciado']}\n\n"
        f"🎓 **Objetivo:** {ejercicio['objetivo']}\n\n"
        f"📥 **Entrada de ejemplo:**\n```text\n{ejercicio['entrada_ejemplo']}\n```\n"
        f"📤 **Salida esperada:**\n```text\n{ejercicio['salida_esperada']}\n```\n"
        f"📦 **Qué entregar:** {LENGUAJES[lenguaje]['entregar']}."
    )
