"""Servicio del histórico del estudiante (Fase 3: estructura).

Cómo se conectará con la app (controladores/acciones.py y controladores/practica.py):
  - Al elegir/ver un tema            → registrar_tema_visto(seudonimo, tema)
  - Al terminar un ejercicio         → registrar_resultado(seudonimo, tema, resuelto)
  - Al iniciar sesión (usuarios/)    → cargar_progreso(seudonimo) para restaurar temas vistos
"""

from trayectoria.modelos import ProgresoTema


def registrar_tema_visto(seudonimo: str, tema: str, repositorio) -> None:
    raise NotImplementedError("Fase 3: histórico del estudiante pendiente de implementar.")


def registrar_resultado(seudonimo: str, tema: str, resuelto: bool, repositorio) -> None:
    raise NotImplementedError("Fase 3: histórico del estudiante pendiente de implementar.")


def cargar_progreso(seudonimo: str, repositorio) -> list[ProgresoTema]:
    raise NotImplementedError("Fase 3: histórico del estudiante pendiente de implementar.")
