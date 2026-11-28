from __future__ import annotations

import os
import uuid
from datetime import date, time

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from asistencias.config import normalizar_database_url
from asistencias.db import get_engine, migrar, session_scope
from asistencias.models import Empleado
from asistencias.services import auth
from asistencias.services.auth import UsuarioActual


@pytest.fixture()
def db_url(tmp_path):
    """
    SQLite por defecto. Con TEST_PG_URL (ej: postgresql://usuario@host:5432/postgres)
    cada prueba usa una base PostgreSQL nueva que se elimina al terminar.
    """
    pg = os.getenv("TEST_PG_URL")
    if not pg:
        url = f"sqlite:///{tmp_path / 'test.db'}"
        migrar(url)
        yield url
        return
    admin_url = normalizar_database_url(pg)
    nombre = f"test_{uuid.uuid4().hex[:12]}"
    admin_eng = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_eng.connect() as c:
        c.execute(text(f'CREATE DATABASE "{nombre}"'))
    url = admin_url.rsplit("/", 1)[0] + f"/{nombre}"
    migrar(url)
    yield url
    get_engine(url).dispose()
    with admin_eng.connect() as c:
        c.execute(text(f'DROP DATABASE "{nombre}" WITH (FORCE)'))
    admin_eng.dispose()


@pytest.fixture()
def sesion(db_url):
    """Devuelve una fábrica de transacciones sobre la base de prueba."""
    return lambda: session_scope(db_url)


@pytest.fixture()
def admin(sesion) -> UsuarioActual:
    with sesion() as s:
        u = auth.crear_usuario(s, "admin", "Admin", "Clave1234", rol="admin", debe_cambiar_password=False)
        return UsuarioActual.de(u)


@pytest.fixture()
def supervisor(sesion) -> UsuarioActual:
    with sesion() as s:
        u = auth.crear_usuario(s, "sup", "Supervisor", "Clave1234", rol="supervisor",
                               hora_limite="07:00", debe_cambiar_password=False)
        return UsuarioActual.de(u)


@pytest.fixture()
def empleados_base(sesion) -> list[int]:
    with sesion() as s:
        emps = [
            Empleado(dui="000000001", nombre="Ana", ruta="R1", contratista="C1", supervisor_hc="JOSE"),
            Empleado(dui="000000002", nombre="Beto", ruta="R2", contratista="C1", supervisor_hc="JUAN"),
            Empleado(dui="000000003", nombre="Carla", ruta="R2", contratista="C2", supervisor_hc=""),
        ]
        s.add_all(emps)
        s.flush()
        return [e.id for e in emps]


def escribir_hc(path, filas: list[dict]) -> str:
    cols = ["RUTA", "NOMBRE - SUPERVISOR", "NOMBRE COMPLETO EMPLEADO ", "CONTRATISTA", "DUI", "PIN",
            "PUESTO", "ESTATUS", "TIPO DE RUTA"]
    pd.DataFrame(filas, columns=cols).to_excel(path, index=False)
    return str(path)


LUNES = date(2026, 6, 1)  # lunes
T = time
