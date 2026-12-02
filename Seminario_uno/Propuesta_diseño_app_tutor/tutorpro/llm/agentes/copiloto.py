"""Agente COPILOTO de práctica.

Diferente del docente: trabaja solo con el estado del ejercicio (no recibe el chat del
docente), responde en JSON y nunca muestra la solución. El código (no el modelo):
- fija el nivel de pista autorizado (core.pedagogia),
- valida y normaliza el JSON (con respuesta segura si falla),
- bloquea cualquier mensaje que contenga la solución (core.seguridad).
"""

from dataclasses import dataclass, field

from core.seguridad import contiene_solucion
from llm.configuracion import limites, modelos
from llm.prompts import bloques
from llm.proveedores.base import ErrorLLM, Peticion, ProveedorLLM
from utils.texto import extraer_json

AGENTE = "copiloto"
ESTADOS = ("correcto", "incorrecto", "incompleto", "bloqueado")

DESCRIPCION_DISPARADOR = {
    "pista": "El estudiante pulsó el botón «Pista».",
    "entrega": "El estudiante entregó su respuesta para que la revises.",
    "error_ejecucion": "Su código falló al ejecutarse: ayúdale a entender el error, sin corregirlo por él.",
    "inactividad": "Lleva varios minutos sin actividad: ofrécele un empujón breve y amable.",
    "mensaje": "El estudiante te escribió un mensaje.",
}

# Mensajes seguros por nivel: se usan si el JSON es inválido o si hubo fuga de la solución
PISTAS_SEGURAS = {
    0: "Sigue adelante: entrega tu respuesta cuando la tengas y la reviso contigo.",
    1: "Compara, paso a paso, lo que hace tu respuesta con la salida esperada. ¿En qué paso empiezan a ser distintas?",
    2: "Revisa qué datos usas en cada paso y en qué orden. ¿Cada variable tiene el valor correcto antes de usarla?",
    3: "Prueba tu idea con un caso más pequeño y anota en una tabla cómo cambia cada variable. ¿Qué valor esperabas en cada paso?",
}
AVISO_SOLUCION = "Mi papel es ayudarte a llegar por tu cuenta, así que no te doy la solución. "


@dataclass
class ContextoCopiloto:
    tema: str
    lenguaje: str                 # nombre del lenguaje de trabajo
    objetivo: str
    enunciado: str
    entrada_ejemplo: str
    salida_esperada: str
    solucion_referencia: str
    respuesta: str
    resultado_ejecucion: str
    intentos: int
    fallidos: int
    nivel_autorizado: int
    disparador: str
    mensaje_estudiante: str = ""
    nombre: str = ""
    ayudas_previas: list[str] = field(default_factory=list)


@dataclass
class RespuestaCopiloto:
    estado: str
    mensaje: str
    nivel_pista_usado: int
    derivar_docente: bool = False
    tema_docente: str | None = None
    json_valido: bool = True
    fuga_bloqueada: bool = False
    tokens_entrada: int = 0
    tokens_salida: int = 0
    latencia_ms: int = 0


def construir_mensaje(ctx: ContextoCopiloto) -> str:
    """Contexto de la llamada: SOLO el estado del ejercicio."""
    previas = "\n".join(f"{i}. {a}" for i, a in enumerate(ctx.ayudas_previas[-2:], 1)) or "(ninguna)"
    return f"""<ejercicio>
ESTUDIANTE: {ctx.nombre or '(sin nombre: no uses ningún nombre)'}
TEMA: {ctx.tema}
LENGUAJE DE TRABAJO: {ctx.lenguaje}
OBJETIVO DE APRENDIZAJE: {ctx.objetivo}
ENUNCIADO:
{ctx.enunciado}
ENTRADA DE EJEMPLO: {ctx.entrada_ejemplo or "(no aplica)"}
SALIDA ESPERADA: {ctx.salida_esperada or "(no aplica)"}
SOLUCION_REFERENCIA (solo para evaluar, NUNCA la muestres):
{ctx.solucion_referencia}
</ejercicio>
<estado>
DISPARADOR: {ctx.disparador} — {DESCRIPCION_DISPARADOR.get(ctx.disparador, "")}
INTENTOS: {ctx.intentos} · FALLIDOS: {ctx.fallidos}
NIVEL_AUTORIZADO: {ctx.nivel_autorizado}
TUS AYUDAS ANTERIORES (no las repitas):
{previas}
</estado>
<respuesta_estudiante>
{ctx.respuesta or "(todavía no ha escrito nada)"}
</respuesta_estudiante>
<resultado_ejecucion>
{ctx.resultado_ejecucion or "(no se ejecutó)"}
</resultado_ejecucion>
<mensaje_estudiante>
{ctx.mensaje_estudiante or "(ninguno)"}
</mensaje_estudiante>"""


def normalizar(datos: dict, ctx: ContextoCopiloto) -> RespuestaCopiloto | None:
    """Valida el esquema y aplica las reglas del código. None si no es válido."""
    estado = str(datos.get("estado", "")).strip().lower()
    mensaje = str(datos.get("mensaje") or "").strip()
    if estado not in ESTADOS or not mensaje:
        return None
    try:
        nivel = int(datos.get("nivel_pista_usado", ctx.nivel_autorizado))
    except (TypeError, ValueError):
        nivel = ctx.nivel_autorizado
    nivel = 0 if estado == "correcto" else max(0, min(nivel, ctx.nivel_autorizado))
    derivar = datos.get("derivar_docente") is True or str(datos.get("derivar_docente")).lower() == "true"
    tema = (str(datos.get("tema_docente") or "").strip() or ctx.tema) if derivar else None
    if tema and tema.lower() in ("null", "none"):
        tema = ctx.tema
    return RespuestaCopiloto(estado, mensaje, nivel, derivar, tema)


def respuesta_segura(ctx: ContextoCopiloto, aviso: str = "") -> RespuestaCopiloto:
    nivel = max(ctx.nivel_autorizado, 1) if ctx.disparador != "entrega" else ctx.nivel_autorizado
    return RespuestaCopiloto(estado="incompleto", mensaje=(aviso + PISTAS_SEGURAS[nivel]).strip(),
                             nivel_pista_usado=nivel, json_valido=False)


def evaluar(proveedor: ProveedorLLM, ctx: ContextoCopiloto) -> RespuestaCopiloto:
    """Consulta al copiloto y aplica validación de esquema y filtro de fuga."""
    prompt = bloques.cargar(AGENTE)
    peticion = Peticion(
        sistema=prompt.renderizar(), mensajes=[{"role": "user", "content": construir_mensaje(ctx)}],
        max_tokens=limites.MAX_TOKENS["copiloto"], modelo=proveedor.modelo_para(AGENTE),
        esfuerzo=modelos.ESFUERZO[AGENTE], agente=AGENTE, tarea=ctx.disparador,
        version_prompt=prompt.version,
    )
    try:
        texto, uso = proveedor.preguntar(peticion)
    except ErrorLLM as e:
        return respuesta_segura(ctx, aviso=f"⚠️ {e} Mientras tanto: ")

    datos = extraer_json(texto)
    respuesta = (normalizar(datos, ctx) if datos else None) or respuesta_segura(ctx)

    if contiene_solucion(respuesta.mensaje, ctx.solucion_referencia):
        nivel = max(min(respuesta.nivel_pista_usado, ctx.nivel_autorizado), 1)
        respuesta.mensaje = AVISO_SOLUCION + PISTAS_SEGURAS[nivel]
        respuesta.nivel_pista_usado = nivel
        respuesta.fuga_bloqueada = True
        if respuesta.estado == "correcto":
            respuesta.estado = "incompleto"

    respuesta.tokens_entrada, respuesta.tokens_salida, respuesta.latencia_ms = uso.entrada, uso.salida, uso.latencia_ms
    return respuesta
