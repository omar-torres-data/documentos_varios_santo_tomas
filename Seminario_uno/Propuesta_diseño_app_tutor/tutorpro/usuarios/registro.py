"""Registro de usuarios.

ESTADO (preproyecto): las reglas de validación están implementadas; el flujo completo de
registro queda documentado para implementarlo (en Django: django-allauth + verificación de correo).
"""

import re

from usuarios.modelos import Usuario

VERSION_CONSENTIMIENTO = "1.0"   # cambia si cambia el texto del consentimiento informado
MIN_LARGO_CONTRASENA = 12
PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_datos(correo: str, nombre: str, contrasena: str, acepta_consentimiento: bool) -> list[str]:
    """Devuelve la lista de problemas encontrados (vacía si todo está bien)."""
    errores = []
    if not PATRON_CORREO.match(correo or ""):
        errores.append("El correo no es válido.")
    if not (nombre or "").strip():
        errores.append("Escribe tu nombre.")
    if len(contrasena or "") < MIN_LARGO_CONTRASENA:
        errores.append(f"La contraseña debe tener al menos {MIN_LARGO_CONTRASENA} caracteres.")
    if not acepta_consentimiento:
        errores.append("Debes aceptar el consentimiento informado para usar el tutor.")
    return errores


def registrar(correo: str, nombre: str, contrasena: str, experiencia: str,
              acepta_consentimiento: bool, repositorio) -> Usuario:
    """Crea la cuenta. Pasos a implementar:
      1. validar_datos(...) → si hay errores, informarlos.
      2. Verificar que el correo no exista (repositorio.buscar_por_correo).
      3. Guardar el usuario con hash_contrasena() (usuarios/autenticacion.py), un seudónimo
         aleatorio y la versión del consentimiento aceptada.
      4. Crear la suscripción inicial (Suscripcion.nueva(usuario.id, "gratuito")).
      5. Enviar el correo de verificación.
    """
    raise NotImplementedError("Fase 3: registro de usuarios pendiente de implementar.")
