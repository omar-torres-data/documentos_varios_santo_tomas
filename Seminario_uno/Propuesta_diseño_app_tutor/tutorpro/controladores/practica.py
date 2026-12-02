"""Práctica con el copiloto: ejecutar el código del estudiante y procesar eventos del copiloto."""

from config import settings
from controladores.sesion import S, lenguaje_actual, proveedor, seudonimo
from core.ejecutor import coincide_salida, ejecutar_python
from data.repositorios import copiloto as repositorio_copiloto
from data.repositorios import eventos as repositorio_eventos
from llm.agentes import copiloto
from llm.prompts.lenguajes import nombre_lenguaje


def ejecutar_entrega(texto: str) -> dict:
    """Ejecuta el código con la entrada de ejemplo y guarda el resultado en el ejercicio."""
    ej = S.ejercicio
    r = ejecutar_python(texto, ej.entrada_ejemplo, settings.EJECUCION_LIMITE_S)
    ej.ultima_ejecucion = {
        "ok": r.ok, "salida": r.salida, "error_tipo": r.error_tipo, "error_mensaje": r.error_mensaje,
        "coincide": r.ok and coincide_salida(r.salida, ej.salida_esperada), "resumen": r.resumen(),
    }
    return ej.ultima_ejecucion


def _contexto(disparador: str, mensaje: str, nivel: int) -> copiloto.ContextoCopiloto:
    """Solo el estado del ejercicio (el copiloto no recibe la conversación del docente)."""
    ej = S.ejercicio
    return copiloto.ContextoCopiloto(
        tema=S.tema, lenguaje=nombre_lenguaje(lenguaje_actual()), objetivo=ej.objetivo,
        enunciado=ej.enunciado or ej.problema, entrada_ejemplo=ej.entrada_ejemplo, salida_esperada=ej.salida_esperada,
        solucion_referencia=ej.solucion_referencia,
        respuesta=S.get("entrega", "") or ej.ultima_entrega,
        resultado_ejecucion=(ej.ultima_ejecucion or {}).get("resumen", ""),
        intentos=ej.intentos, fallidos=ej.fallidos, nivel_autorizado=nivel, disparador=disparador,
        mensaje_estudiante=mensaje, nombre=S.nombre,
        ayudas_previas=[a["texto"] for a in ej.ayudas
                        if a["rol"] == "copiloto" and a.get("disparador") != "inicio"],
    )


def _registrar(disparador: str, r: copiloto.RespuestaCopiloto):
    ej = S.ejercicio
    repositorio_copiloto.registrar_interaccion({
        "estudiante": seudonimo(), "ejercicio_id": ej.id, "tema": S.tema, "lenguaje": lenguaje_actual(),
        "disparador": disparador, "intentos": ej.intentos, "nivel_pista": r.nivel_pista_usado,
        "estado": r.estado, "derivar_docente": r.derivar_docente, "tema_docente": r.tema_docente,
        "json_valido": r.json_valido, "fuga_bloqueada": r.fuga_bloqueada,
        "tokens_entrada": r.tokens_entrada, "tokens_salida": r.tokens_salida,
        "latencia_ms": r.latencia_ms,
    })


def procesar_evento() -> str | None:
    """Procesa el evento pendiente del copiloto. Devuelve un aviso si el registro falló."""
    pend, ej = S.pendiente_copiloto, S.ejercicio
    try:
        disparador, mensaje = pend["disparador"], pend["mensaje"]
        if mensaje:
            ej.ayudas.append({"rol": "estudiante", "texto": mensaje})
        nivel = ej.nivel_autorizado(disparador)          # el código decide el nivel
        r = copiloto.evaluar(proveedor(), _contexto(disparador, mensaje, nivel))
        ej.registrar_respuesta(disparador, r.estado, r.nivel_pista_usado, valida=r.json_valido)
        ej.ayudas.append({"rol": "copiloto", "texto": r.mensaje, "estado": r.estado,
                          "nivel": r.nivel_pista_usado, "disparador": disparador,
                          "derivar": r.derivar_docente, "tema_docente": r.tema_docente})
        try:
            _registrar(disparador, r)
        except Exception as e:  # el registro nunca debe romper la clase
            return f"No se pudo guardar el registro: {e}"
        return None
    finally:
        S.pendiente_copiloto = None


def interacciones_del_estudiante() -> list[dict]:
    """Ayudas del copiloto guardadas para este estudiante (por su seudónimo)."""
    try:
        return repositorio_copiloto.listar(estudiante=seudonimo())
    except Exception:
        return []


def eventos_del_estudiante() -> list[dict]:
    """Llamadas al modelo guardadas para este estudiante (telemetría)."""
    try:
        return repositorio_eventos.listar(estudiante=seudonimo())
    except Exception:
        return []
