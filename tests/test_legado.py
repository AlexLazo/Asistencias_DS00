"""La importación de la base anterior es fiel e idempotente."""

from __future__ import annotations

import hashlib
import sqlite3

from sqlalchemy import func, select

from asistencias import legado
from asistencias.models import Asistencia, Empleado, Usuario
from asistencias.services import auth

ESQUEMA_V4 = """
CREATE TABLE supervisores (id INTEGER PRIMARY KEY, usuario TEXT UNIQUE, contrasena TEXT, nombre TEXT,
    hora_limite TEXT DEFAULT '08:00', activo INTEGER DEFAULT 1, creado_en TIMESTAMP);
CREATE TABLE empleados (id INTEGER PRIMARY KEY, nombre TEXT, ruta TEXT, tipo_ruta TEXT, posicion TEXT,
    contratista TEXT, supervisor TEXT, dui TEXT UNIQUE, pin TEXT, activo INTEGER DEFAULT 1, cargado_en TIMESTAMP);
CREATE TABLE asistencias (id INTEGER PRIMARY KEY, empleado_id INTEGER, supervisor_id INTEGER, fecha TEXT,
    hora_entrada TEXT, estado TEXT, observaciones TEXT, registrado_en TIMESTAMP);
"""


def _base_vieja(path):
    c = sqlite3.connect(path)
    c.executescript(ESQUEMA_V4)
    c.execute("INSERT INTO supervisores VALUES (1,'supervisor',?,'Supervisor General','07:30',1,NULL)",
              (hashlib.sha256(b"sv2024").hexdigest(),))
    c.executemany("INSERT INTO empleados VALUES (?,?,?,?,?,?,?,?,?,1,NULL)", [
        (10, "Ana", "R1", "", "", "C1", "JOSE", "000000001", None),
        (11, "Beto", "R2", "", "", "C1", "", "2", None),  # DUI sin ceros
    ])
    c.executemany("INSERT INTO asistencias VALUES (?,?,?,?,?,?,NULL,NULL)", [
        (1, 10, 1, "2026-06-01", "06:55:00", "presente"),
        (2, 11, 1, "2026-06-01", "07:45:00", "tardanza"),
        (3, 99, 1, "2026-06-01", "07:00:00", "presente"),  # huérfano
    ])
    c.commit()
    c.close()


def test_importacion_legado(sesion, tmp_path):
    vieja = tmp_path / "vieja.db"
    _base_vieja(vieja)
    with sesion() as s:
        r = legado.importar(s, str(vieja))
    assert (r.usuarios, r.empleados_nuevos, r.asistencias, r.asistencias_omitidas) == (1, 2, 2, 1)

    with sesion() as s:
        u = s.scalar(select(Usuario))
        assert u.rol == "admin" and u.debe_cambiar_password and u.hora_limite == "07:30"
        assert auth.autenticar(s, "supervisor", "sv2024")[0] is not None
        beto = s.scalar(select(Empleado).where(Empleado.dui == "000000002"))
        a = s.scalar(select(Asistencia).where(Asistencia.empleado_id == beto.id))
        assert a.estado == "tardanza" and a.origen == "legado" and a.hora_limite_aplicada == "07:30"

    with sesion() as s:  # segunda vez: no duplica
        r2 = legado.importar(s, str(vieja))
        assert (r2.usuarios, r2.empleados_nuevos, r2.asistencias) == (0, 0, 0)
        assert s.scalar(select(func.count()).select_from(Asistencia)) == 2
