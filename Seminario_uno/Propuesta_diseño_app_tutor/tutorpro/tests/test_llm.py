"""Pruebas de la carpeta llm/: proveedores, prompts por bloques, tareas, historial y docente.
Ninguna llama a un modelo real: se usa el proveedor simulado."""

import pytest

from llm.agentes.docente import Docente, Perfil
from llm.memoria.historial import GestorHistorial, PoliticaHistorial
from llm.prompts import bloques
from llm.prompts.tareas import plantillas, tarea
from llm.proveedores.base import ErrorLLM, ProveedorLLM
from llm.proveedores.fabrica import crear_proveedor
from llm.proveedores.simulado import ProveedorSimulado
from telemetria.eventos import DETENIDA
from telemetria.proveedor_con_telemetria import ProveedorConTelemetria

PERFIL = Perfil("Omar", "Nunca he programado", "Variables", "básico", "🟢", "python")


# ---------------------------------------------------------------- proveedores
def test_fabrica_crea_el_proveedor_pedido():
    proveedor = crear_proveedor("simulado")
    assert isinstance(proveedor, ProveedorLLM) and proveedor.nombre == "simulado"


def test_fabrica_rechaza_un_proveedor_desconocido():
    with pytest.raises(ValueError, match="Proveedor desconocido"):
        crear_proveedor("no_existe")


# ---------------------------------------------------------------- prompts por bloques
@pytest.mark.parametrize("agente", ["docente", "copiloto", "ejercicios"])
def test_cada_agente_tiene_los_siete_bloques(agente):
    prompt = bloques.cargar(agente)
    assert all(getattr(prompt, campo) for campo in bloques.BLOQUES.values() if campo != "ejemplos")


def test_falta_un_bloque_da_un_error_claro():
    with pytest.raises(bloques.ErrorPrompt, match="FILTROS"):
        bloques.PromptSistema.desde_texto(
            "[ROL]\nx\n[CONTEXTO]\nx\n[TAREA]\nx\n[COMPORTAMIENTO]\nx\n"
            "[FORMATO DE SALIDA]\nx\n[EJEMPLOS]\n", origen="prueba.txt")


def test_el_contexto_va_al_final_y_se_rellena():
    texto = bloques.cargar("docente").renderizar(nombre="Omar", experiencia="Un poco", tema="Listas",
                                                 nivel="básico", lenguaje="Python")
    assert texto.startswith("[ROL]")
    assert texto.rindex("[CONTEXTO]") > texto.index("[EJEMPLOS]")   # lo variable al final (caché)
    assert "Omar" in texto and "Listas" in texto and "{nombre}" not in texto


def test_la_version_cambia_si_cambia_el_prompt():
    prompt = bloques.cargar("copiloto")
    otro = bloques.PromptSistema(**{**prompt.__dict__, "rol": prompt.rol + " (editado)"})
    assert prompt.version != otro.version and len(prompt.version) == 8


# ---------------------------------------------------------------- tareas
def test_existen_todas_las_tareas_que_usan_los_agentes():
    necesarias = {"EXPLICAR", "CLASE", "EJERCICIO", "RESPONDER_ENSENAR", "RESPONDER_SIMPLE",
                  "RESPONDER_PRACTICAR", "RESPONDER_CONCEPTO"}
    assert necesarias <= set(plantillas())


def test_la_tarea_incluye_las_piezas_del_lenguaje():
    texto = tarea("RESPONDER_ENSENAR", "natural", pregunta="¿qué es un if?")
    assert "pseudocódigo" in texto and "PROHIBIDO mostrar Python" in texto


# ---------------------------------------------------------------- pendiente 3: texto plano
MARCAS_MARKDOWN = ("#", "- ", "* ", "> ", "```", "|")


def _lineas_con_markdown(texto: str) -> list[str]:
    return [l for l in texto.splitlines()
            if l.lstrip().startswith(MARCAS_MARKDOWN) or "**" in l or "`" in l]


@pytest.mark.parametrize("agente", ["docente", "copiloto", "ejercicios"])
def test_los_prompts_de_sistema_son_texto_plano(agente):
    texto = bloques.cargar(agente).renderizar(nombre="Ana", experiencia="x", tema="x",
                                              nivel="x", lenguaje="Python")
    assert _lineas_con_markdown(texto) == []


@pytest.mark.parametrize("lenguaje", ["natural", "python"])
def test_las_tareas_son_texto_plano(lenguaje):
    for nombre in plantillas():
        texto = tarea(nombre, lenguaje, tema="Listas", nivel="básico", pregunta="hola",
                      ejercicio="Suma dos números.")
        assert _lineas_con_markdown(texto) == [], nombre


# ---------------------------------------------------------------- pendiente 5: sin tablero
def test_ninguna_tarea_menciona_ni_recibe_el_tablero():
    for nombre, plantilla in plantillas().items():
        assert "{tablero}" not in plantilla and "@@" not in plantilla, nombre
    assert "tablero" not in bloques.cargar("docente").renderizar().lower()


# ---------------------------------------------------------------- historial
def chat(n: int, largo: int = 20) -> list[dict]:
    return [{"role": "user" if i % 2 == 0 else "assistant", "content": f"{i}:" + "x" * largo}
            for i in range(n)]


def test_historial_ventana_recorte_y_formato():
    gestor = GestorHistorial(PoliticaHistorial(max_mensajes=4, max_chars_mensaje=10,
                                               presupuesto_tokens=10_000))
    h = gestor.preparar(chat(9))   # termina en 'user' (el mensaje que está por responderse)
    assert [m["role"] for m in h] == ["user", "assistant"]          # empieza user, termina assistant
    assert all("recortado" in m["content"] for m in h)              # mensajes largos recortados


def test_historial_respeta_el_presupuesto_de_tokens():
    gestor = GestorHistorial(PoliticaHistorial(max_mensajes=20, max_chars_mensaje=1000,
                                               presupuesto_tokens=100, chars_por_token=4))
    h = gestor.preparar(chat(20, largo=150))
    assert gestor.estimar_tokens(h) <= 100 and h and h[-1]["content"].startswith("19:")


def test_historial_vacio():
    assert GestorHistorial().preparar([]) == []


# ---------------------------------------------------------------- agente docente
def test_docente_responde_con_historial_y_contexto():
    proveedor = ProveedorSimulado(["Te lo explico en el tablero."])
    docente = Docente(proveedor, PERFIL)
    texto = "".join(docente.responder("¿qué es una variable?", chat(4), "ensenar"))
    peticion = proveedor.peticiones[0]
    assert texto.strip() == "Te lo explico en el tablero."
    assert "Omar" in peticion.sistema and peticion.agente == "docente"
    assert peticion.mensajes[-1]["role"] == "user" and "¿qué es una variable?" in peticion.mensajes[-1]["content"]
    assert len(peticion.mensajes) > 1                                # incluye historial
    assert peticion.esfuerzo == "low"                                # chat: razonamiento mínimo


def test_docente_muestra_un_aviso_si_el_proveedor_falla():
    docente = Docente(ProveedorSimulado(error="Sin conexión"), PERFIL)
    assert "❌ Sin conexión" in "".join(docente.explicar())


# ---------------------------------------------------------------- telemetría
def test_telemetria_registra_cada_llamada_sin_cambiar_la_respuesta():
    eventos = []
    medido = ProveedorConTelemetria(ProveedorSimulado(["hola mundo"]), registrar=eventos.append)
    docente = Docente(medido, PERFIL)
    assert "".join(docente.explicar()).strip() == "hola mundo"
    e = eventos[0]
    assert e.ok and e.agente == "docente" and e.tarea == "explicar" and e.tokens_salida > 0
    assert e.proveedor == "simulado" and e.version_prompt


def test_telemetria_registra_los_errores():
    eventos = []
    medido = ProveedorConTelemetria(ProveedorSimulado(error="falló"), registrar=eventos.append)
    with pytest.raises(ErrorLLM):
        medido.preguntar(medido_peticion())
    assert eventos and not eventos[0].ok and eventos[0].error == "falló"


def test_telemetria_registra_una_llamada_detenida():
    eventos = []
    medido = ProveedorConTelemetria(ProveedorSimulado(["uno dos tres cuatro"]), registrar=eventos.append)
    peticion = medido_peticion()
    peticion.sistema = "Eres un docente. " * 10      # consumo estimado con el texto enviado
    trozos = medido.preguntar_en_streaming(peticion)
    next(trozos)
    trozos.close()                       # el estudiante pulsó Detener
    assert len(eventos) == 1 and eventos[0].error == DETENIDA and eventos[0].ok
    assert eventos[0].tokens_entrada > 0


def medido_peticion():
    from llm.proveedores.base import Peticion
    return Peticion(sistema="s", mensajes=[{"role": "user", "content": "x"}], max_tokens=10,
                    modelo="claude-haiku-5-5", agente="copiloto", tarea="pista")
