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


def _respaldo_v4(path):
    """Mismo formato que DB.exportar_excel() de la v4."""
    import pandas as pd

    asis = pd.DataFrame([
        {"empleado_id": 10, "nombre": "Ana", "ruta": "R1", "tipo_ruta": "", "posicion": "", "contratista": "C1",
         "dui": "000000001", "fecha": "2026-06-01", "hora_entrada": "06:55:00", "estado": "presente", "supervisor_id": 1},
        {"empleado_id": 10, "nombre": "Ana", "ruta": "R1", "tipo_ruta": "", "posicion": "", "contratista": "C1",
         "dui": "000000001", "fecha": "2026-06-02", "hora_entrada": "07:45:00", "estado": "tardanza", "supervisor_id": 1},
        {"empleado_id": 12, "nombre": "Nuevo", "ruta": "R3", "tipo_ruta": "", "posicion": "", "contratista": "C2",
         "dui": "000000009", "fecha": "2026-06-02", "hora_entrada": "06:00:00", "estado": "presente", "supervisor_id": 1},
    ])
    emps = pd.DataFrame([
        {"id": 10, "nombre": "Ana", "ruta": "R1", "tipo_ruta": "", "posicion": "", "contratista": "C1",
         "supervisor": "JOSE", "dui": "000000001", "pin": None, "activo": 1, "cargado_en": None},
        {"id": 11, "nombre": "Beto", "ruta": "R2", "tipo_ruta": "", "posicion": "", "contratista": "C1",
         "supervisor": "", "dui": "000000002", "pin": "77", "activo": 1, "cargado_en": None},
    ])
    with pd.ExcelWriter(path) as w:
        asis.to_excel(w, sheet_name="Asistencias", index=False)
        pd.DataFrame({"Ruta": []}).to_excel(w, sheet_name="Por_Ruta", index=False)
        emps.to_excel(w, sheet_name="Empleados", index=False)
    return str(path)


def test_importacion_respaldo_excel(sesion, tmp_path):
    archivo = _respaldo_v4(tmp_path / "respaldo.xlsx")
    with sesion() as s:
        r = legado.importar_respaldo_excel(s, archivo)
    assert (r.empleados_nuevos, r.asistencias, r.asistencias_omitidas) == (3, 3, 0)
    with sesion() as s:
        ana = s.scalar(select(Empleado).where(Empleado.dui == "000000001"))
        assert ana.supervisor_hc == "JOSE"
        assert s.scalar(select(Empleado.pin).where(Empleado.dui == "000000002")) == "77"
        estados = sorted(a.estado for a in s.scalars(select(Asistencia).where(Asistencia.empleado_id == ana.id)))
        assert estados == ["presente", "tardanza"]
    with sesion() as s:  # idempotente
        r2 = legado.importar_respaldo_excel(s, archivo)
        assert (r2.empleados_nuevos, r2.asistencias, r2.asistencias_omitidas) == (0, 0, 3)


def test_respaldo_invalido(sesion, tmp_path):
    import pandas as pd
    import pytest

    p = tmp_path / "otro.xlsx"
    pd.DataFrame({"x": [1]}).to_excel(p, index=False)
    with sesion() as s, pytest.raises(ValueError, match="respaldo"):
        legado.importar_respaldo_excel(s, str(p))


def test_rescate_automatico_desde_database_path(sesion, tmp_path, monkeypatch):
    vieja = tmp_path / "volumen.db"
    _base_vieja(vieja)
    monkeypatch.setenv("DATABASE_PATH", str(vieja))
    with sesion() as s:
        assert legado.importar_automatico(s).asistencias == 2
    with sesion() as s:  # con datos ya cargados no vuelve a importar
        assert legado.importar_automatico(s) is None
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "no_existe.db"))
    with sesion() as s:
        assert legado.importar_automatico(s) is None


def test_sqlite_en_volumen_de_railway(tmp_path, monkeypatch):
    from asistencias import config

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("RAILWAY_VOLUME_MOUNT_PATH", str(tmp_path / "vol"))
    config.get_settings.cache_clear()
    try:
        assert config.get_settings().database_url == f"sqlite:///{tmp_path / 'vol' / 'asistencias_v5.db'}"
    finally:
        config.get_settings.cache_clear()
