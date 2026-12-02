"""Pruebas de las reglas ya implementadas de usuarios/ (Fase 3: estructura)."""

from datetime import date

import pytest

from usuarios.autenticacion import hash_contrasena, verificar_contrasena
from usuarios.modelos import Suscripcion
from usuarios.registro import validar_datos
from usuarios.suscripciones import puede_usar_tutor


def test_validacion_de_registro():
    assert validar_datos("ana@correo.co", "Ana", "una-clave-segura", True) == []
    errores = validar_datos("no-es-correo", "", "corta", False)
    assert len(errores) == 4


def test_la_contrasena_se_guarda_con_hash_y_se_verifica():
    guardado = hash_contrasena("una-clave-segura")
    assert "una-clave-segura" not in guardado and guardado.startswith("scrypt$")
    assert verificar_contrasena("una-clave-segura", guardado)
    assert not verificar_contrasena("otra-clave", guardado)


def test_vigencia_de_la_suscripcion():
    s = Suscripcion.nueva("u1", "mensual", inicio=date(2026, 11, 1))
    assert s.fin == date(2026, 12, 1)
    assert s.vigente(date(2026, 11, 15)) and not s.vigente(date(2026, 12, 2))
    assert Suscripcion.nueva("u1", "gratuito", inicio=date(2026, 1, 1)).vigente(date(2030, 1, 1))
    with pytest.raises(ValueError):
        Suscripcion.nueva("u1", "vip")


def test_puede_usar_el_tutor_segun_sus_suscripciones():
    class RepositorioFalso:
        def suscripciones_de(self, usuario_id):
            vencida = Suscripcion.nueva(usuario_id, "mensual", inicio=date(2026, 1, 1))
            cancelada = Suscripcion("u1", "curso", date(2026, 11, 1), estado="cancelada")
            return [vencida, cancelada]
    assert not puede_usar_tutor("u1", RepositorioFalso(), hoy=date(2026, 11, 10))
