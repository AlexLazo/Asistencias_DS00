"""Prueba de humo de la interfaz completa con AppTest de Streamlit."""

from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest

from asistencias import config, db
from asistencias.models import Empleado

PAGINAS = ["dashboard", "registro", "reportes", "empleados", "config"]


@pytest.fixture()
def app_db(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'app.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("ADMIN_USER", "jefe")
    monkeypatch.setenv("ADMIN_PASSWORD", "Inicial2026")
    config.get_settings.cache_clear()
    db.migrar(url)
    with db.session_scope(url) as s:
        s.add_all([Empleado(dui=f"00000000{i}", nombre=f"Empleado <b>{i}</b>", ruta=f"R{i % 2}",
                            contratista="C1", supervisor_hc="JOSE") for i in range(1, 6)])
    yield url
    config.get_settings.cache_clear()


def _login(at: AppTest, usuario: str, pw: str) -> AppTest:
    at.text_input[0].input(usuario)
    at.text_input[1].input(pw)
    return at.button[0].click().run()


def _sin_errores(at: AppTest):
    assert not at.exception, [e.value for e in at.exception]


def test_flujo_completo(app_db):
    at = AppTest.from_file("../app.py", default_timeout=120)
    at.run()
    _sin_errores(at)
    assert "s" not in at.query_params

    _login(at, "jefe", "mala")
    assert any("incorrectos" in e.value for e in at.error)

    _login(at, "jefe", "Inicial2026")
    _sin_errores(at)
    assert any("Cambia tu contraseña" in m.value for m in at.markdown)  # admin inicial debe cambiarla
    at.text_input[0].input("Inicial2026")
    at.text_input[1].input("Definitiva2026")
    at.text_input[2].input("Definitiva2026")
    at.button[0].click().run()
    _sin_errores(at)

    for p in PAGINAS:
        at.button(key=f"nav_{p}").click().run()
        _sin_errores(at)

    # El HTML de los nombres se escapa (no se inyecta)
    at.button(key="nav_registro").click().run()
    assert not any("<b>1</b>" in m.value for m in at.markdown)

    # Modo rápido: registrar una entrada
    at.button(key="rp_reg").click().run()
    _sin_errores(at)
    assert at.metric[0].value == "1"

    # Cerrar sesión revoca el token
    at.button(key="logout").click().run()
    assert "s" not in at.query_params
    assert at.text_input[0].label == "Usuario"
