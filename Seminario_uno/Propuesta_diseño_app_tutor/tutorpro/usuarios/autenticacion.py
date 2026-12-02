"""Contraseñas e inicio de sesión.

ESTADO (preproyecto): el hash seguro de contraseñas está implementado (scrypt, biblioteca
estándar); el inicio de sesión queda documentado (en Django: django-allauth + Argon2).
"""

import base64
import hashlib
import hmac
import os

# Parámetros de scrypt recomendados para contraseñas interactivas
_N, _R, _P, _LARGO = 2 ** 14, 8, 1, 32


def hash_contrasena(contrasena: str) -> str:
    """Devuelve 'scrypt$<sal>$<hash>' (nunca se guarda la contraseña en claro)."""
    sal = os.urandom(16)
    huella = hashlib.scrypt(contrasena.encode("utf-8"), salt=sal, n=_N, r=_R, p=_P, dklen=_LARGO)
    return "scrypt${}${}".format(base64.b64encode(sal).decode(), base64.b64encode(huella).decode())


def verificar_contrasena(contrasena: str, guardado: str) -> bool:
    try:
        metodo, sal, huella = guardado.split("$")
    except ValueError:
        return False
    if metodo != "scrypt":
        return False
    calculada = hashlib.scrypt(contrasena.encode("utf-8"), salt=base64.b64decode(sal),
                               n=_N, r=_R, p=_P, dklen=_LARGO)
    return hmac.compare_digest(calculada, base64.b64decode(huella))   # comparación en tiempo constante


def iniciar_sesion(correo: str, contrasena: str, repositorio):
    """Pasos a implementar:
      1. Limitar intentos (p. ej. 5 fallos en 15 minutos bloquean temporalmente).
      2. Buscar el usuario por correo y verificar_contrasena(); mensaje de error genérico.
      3. Comprobar que la suscripción esté vigente (usuarios/suscripciones.py).
      4. Guardar en la sesión el id y el seudónimo; registrar el evento de inicio de sesión.
    """
    raise NotImplementedError("Fase 3: inicio de sesión pendiente de implementar.")
