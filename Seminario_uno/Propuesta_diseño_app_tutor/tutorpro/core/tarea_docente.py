"""Tarea del DOCENTE que se ejecuta en segundo plano.

Generar y mostrar están separados:
  - GENERAR: un hilo pide la respuesta al modelo y guarda cada trozo en `tarea.texto`.
  - MOSTRAR: las pestañas y el chat solo dibujan lo que ya está guardado.

Cambiar de pestaña recarga la página, pero no toca el hilo: la explicación no se repite ni
se pierde. El botón Detener solo levanta una señal; el hilo la revisa en cada trozo, deja de
pedir texto y así se corta la conexión con el modelo (no se pagan los tokens que faltaban).

Estados:  pendiente → en_curso → terminada | detenida | error

Este módulo no usa Streamlit: se puede probar sin la interfaz.
"""

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, Iterator

PENDIENTE, EN_CURSO, TERMINADA, DETENIDA, ERROR = "pendiente", "en_curso", "terminada", "detenida", "error"
FINALES = (TERMINADA, DETENIDA, ERROR)

# Regla del código (no del modelo): en modo enseñar, una respuesta del chat más larga que
# esto ya es una explicación y se muestra en el tablero.
UMBRAL_EXPLICACION = 350

ACCIONES_DE_TABLERO = ("explicar", "clase", "ejercicio")

# Si nadie mira la pantalla durante este tiempo (el estudiante cerró el navegador), la tarea
# se detiene sola: así no se siguen pagando tokens de una respuesta que nadie leerá.
ABANDONO_S = 30


@dataclass
class TareaDocente:
    accion: str                         # explicar | clase | ejercicio | responder
    actividad: str                      # pestaña dueña: explicar | clase | reto
    datos: dict = field(default_factory=dict)   # responder: pregunta, chat, modo, ejercicio
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    estado: str = PENDIENTE
    texto: str = ""                     # lo que el docente lleva escrito
    resultado: dict | None = None       # ejercicio: los datos generados (con la solución oculta)
    error: str = ""
    ultimo_latido: float = field(default_factory=time.monotonic)
    _senal_detener: threading.Event = field(default_factory=threading.Event, repr=False)
    _hilo: threading.Thread | None = field(default=None, repr=False)

    # ---- consultas -------------------------------------------------------
    @property
    def activa(self) -> bool:
        return self.estado not in FINALES

    @property
    def detencion_pedida(self) -> bool:
        return self._senal_detener.is_set()

    def destino(self) -> str:
        """'tablero' o 'chat': dónde se muestra el texto. Lo decide el código, no el modelo."""
        if self.accion in ACCIONES_DE_TABLERO:
            return "tablero"
        if self.datos.get("modo") == "ensenar" and len(self.texto) > UMBRAL_EXPLICACION:
            return "tablero"
        return "chat"

    # ---- órdenes ---------------------------------------------------------
    def detener(self):
        """Pide detener la tarea. Si aún no había empezado, queda detenida de inmediato."""
        self._senal_detener.set()
        if self.estado == PENDIENTE:
            self.estado = DETENIDA

    def latido(self):
        """La pantalla avisa que alguien sigue mirando (lo llama cada refresco de la vista)."""
        self.ultimo_latido = time.monotonic()

    def abandonada(self, abandono_s: float = ABANDONO_S) -> bool:
        return time.monotonic() - self.ultimo_latido > abandono_s

    def esperar(self, segundos: float | None = None):
        """Espera a que el hilo termine (lo usan las pruebas)."""
        if self._hilo:
            self._hilo.join(segundos)


def ejecutar(tarea: TareaDocente, generar: Callable[[TareaDocente], Iterator[str]],
             en_segundo_plano: bool = True, abandono_s: float = ABANDONO_S):
    """Ejecuta la tarea UNA sola vez: guarda en `tarea.texto` cada trozo que entrega `generar`."""
    if tarea.estado != PENDIENTE:
        return  # en curso o ya terminada: nunca se ejecuta dos veces
    tarea.estado = EN_CURSO
    tarea.latido()

    def trabajo():
        trozos = None
        try:
            trozos = generar(tarea)
            for trozo in trozos:
                if tarea.abandonada(abandono_s):
                    tarea.detener()     # nadie la está viendo
                if tarea.detencion_pedida:
                    break
                tarea.texto += trozo
        except Exception as e:          # cualquier falla queda en la tarea, nunca rompe la app
            tarea.error = str(e) or type(e).__name__
            tarea.estado = ERROR
            return
        finally:
            cerrar = getattr(trozos, "close", None)
            if cerrar:
                cerrar()                # corta la transmisión del proveedor si se detuvo
        tarea.estado = DETENIDA if tarea.detencion_pedida else TERMINADA

    if en_segundo_plano:
        tarea._hilo = threading.Thread(target=trabajo, name=f"docente-{tarea.id}", daemon=True)
        tarea._hilo.start()
    else:
        trabajo()
