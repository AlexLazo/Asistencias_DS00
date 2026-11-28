from __future__ import annotations

import hashlib
from datetime import timedelta

import pytest

from asistencias import security
from asistencias.models import Sesion, Usuario
from asistencias.services import auth


def test_bcrypt_y_formato_heredado():
    h = security.hash_password("Clave1234")
    assert h.startswith("$2") and security.verify_password("Clave1234", h)
    assert not security.verify_password("otra", h)
    legado = security.LEGACY_PREFIX + hashlib.sha256(b"sv2024").hexdigest()
    assert security.verify_password("sv2024", legado)
    assert security.needs_rehash(legado)


@pytest.mark.parametrize("pw,ok", [("corta1", False), ("solotexto", False), ("12345678", False), ("Clave1234", True)])
def test_politica_password(pw, ok):
    assert (security.validar_password(pw) is None) == ok


def test_login_correcto_e_incorrecto(sesion, admin):
    with sesion() as s:
        u, err = auth.autenticar(s, "ADMIN", "Clave1234")  # usuario sin distinguir mayúsculas
    assert u and u.es_admin and err == ""
    with sesion() as s:
        u, err = auth.autenticar(s, "admin", "mala")
    assert u is None and "incorrectos" in err
    with sesion() as s:
        u, err = auth.autenticar(s, "noexiste", "x")
    assert u is None and "incorrectos" in err  # mismo mensaje: no revela si el usuario existe


def test_bloqueo_tras_intentos_fallidos_persiste(sesion, admin):
    for _ in range(auth.MAX_INTENTOS):
        with sesion() as s:
            auth.autenticar(s, "admin", "mala")
    with sesion() as s:  # incluso con la contraseña correcta
        u, err = auth.autenticar(s, "admin", "Clave1234")
    assert u is None and "bloqueada" in err


def test_password_heredado_se_migra_a_bcrypt(sesion):
    with sesion() as s:
        s.add(Usuario(usuario="viejo", nombre="Viejo", rol="supervisor", hora_limite="08:00",
                      password_hash=security.LEGACY_PREFIX + hashlib.sha256(b"sv2024").hexdigest()))
    with sesion() as s:
        u, _ = auth.autenticar(s, "viejo", "sv2024")
        assert u is not None
    with sesion() as s:
        assert s.get(Usuario, u.id).password_hash.startswith("$2")


def test_sesion_valida_revocada_expirada_y_atada_al_navegador(sesion, admin):
    with sesion() as s:
        tok = auth.crear_sesion(s, admin.id, "Chrome")
    with sesion() as s:
        assert auth.validar_sesion(s, tok, "Chrome").id == admin.id
        assert auth.validar_sesion(s, tok, "Firefox") is None  # otro navegador
        assert auth.validar_sesion(s, "inventado", "Chrome") is None
        # el token nunca se guarda en claro
        assert s.get(Sesion, tok) is None
    with sesion() as s:
        auth.revocar_sesion(s, tok)
    with sesion() as s:
        assert auth.validar_sesion(s, tok, "Chrome") is None

    with sesion() as s:
        tok2 = auth.crear_sesion(s, admin.id, "Chrome")
        ses = s.get(Sesion, security.hash_token(tok2))
        ses.expira_en = ses.expira_en - timedelta(days=2)
    with sesion() as s:
        assert auth.validar_sesion(s, tok2, "Chrome") is None


def test_cambiar_password_revoca_otras_sesiones(sesion, admin):
    with sesion() as s:
        actual = auth.crear_sesion(s, admin.id, "A")
        otra = auth.crear_sesion(s, admin.id, "B")
    with sesion() as s:
        auth.cambiar_password(s, admin.id, "Clave1234", "NuevaClave99", token_actual=actual)
    with sesion() as s:
        assert auth.validar_sesion(s, actual, "A") is not None
        assert auth.validar_sesion(s, otra, "B") is None
        assert auth.autenticar(s, "admin", "NuevaClave99")[0] is not None


def test_no_se_puede_quitar_el_ultimo_admin(sesion, admin):
    with sesion() as s, pytest.raises(ValueError, match="administrador"):
        auth.actualizar_usuario(s, admin.id, admin.id, rol="supervisor")
    with sesion() as s, pytest.raises(ValueError, match="administrador"):
        auth.actualizar_usuario(s, admin.id, admin.id, activo=False)


def test_usuario_inactivo_no_entra(sesion, admin, supervisor):
    with sesion() as s:
        tok = auth.crear_sesion(s, supervisor.id, "X")
        auth.actualizar_usuario(s, supervisor.id, admin.id, activo=False)
    with sesion() as s:
        assert auth.autenticar(s, "sup", "Clave1234")[0] is None
        assert auth.validar_sesion(s, tok, "X") is None


def test_admin_inicial_se_crea_una_sola_vez(sesion):
    with sesion() as s:
        pw = auth.asegurar_admin_inicial(s)
    assert pw  # sin ADMIN_PASSWORD se genera una temporal
    with sesion() as s:
        assert auth.asegurar_admin_inicial(s) is None
        u, _ = auth.autenticar(s, "admin", pw)
        assert u.es_admin and u.debe_cambiar_password
