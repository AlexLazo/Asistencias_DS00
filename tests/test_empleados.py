from __future__ import annotations

import pytest
from sqlalchemy import select

from asistencias.models import Asistencia, Empleado
from asistencias.services import asistencia, empleados

from .conftest import LUNES, T, escribir_hc


@pytest.mark.parametrize("raw,esperado", [
    ("06185941-2", "061859412"), ("61859412", "061859412"), ("61859412.0", "061859412"),
    (61859412.0, "061859412"), (" 061859412 ", "061859412"), ("abc", None), ("", None),
    (None, None), ("1234567890", None),
])
def test_normalizar_dui(raw, esperado):
    assert empleados.normalizar_dui(raw) == esperado


def _fila(dui, nombre, ruta="R1", estatus="ACTIVO", sup="JOSE", pin=None):
    return {"RUTA": ruta, "NOMBRE - SUPERVISOR": sup, "NOMBRE COMPLETO EMPLEADO ": nombre,
            "CONTRATISTA": "C1", "DUI": dui, "PIN": pin, "PUESTO": "Aux", "ESTATUS": estatus,
            "TIPO DE RUTA": "T"}


def test_lectura_hc_omite_invalidos_duplicados_e_inactivos(tmp_path):
    path = escribir_hc(tmp_path / "hc.xlsx", [
        _fila("00000001-1", "Ana"),
        _fila("", "SinDui"),
        _fila("00000001-1", "Duplicada"),
        _fila("000000022", "Inactivo", estatus="BAJA"),
        _fila("000000033", "Con PIN", pin="1234.0"),
    ])
    lec = empleados.leer_hc(path)
    assert list(lec.filas["dui"]) == ["000000011", "000000033"]
    assert lec.filas.loc[1, "pin"] == "1234"
    assert lec.duis_inactivos == {"000000022"}
    assert {o["motivo"].split()[0] for o in lec.omitidos} == {"DUI"}
    assert len(lec.omitidos) == 2


def test_columnas_obligatorias(tmp_path):
    import pandas as pd
    p = tmp_path / "malo.xlsx"
    pd.DataFrame({"NOMBRE": ["x"]}).to_excel(p, index=False)
    assert set(empleados.leer_hc(p).columnas_faltantes) == {"RUTA", "CONTRATISTA", "DUI"}


def test_reimportar_hc_conserva_ids_e_historial(sesion, admin, tmp_path):
    """El bug original: recargar el HC borraba empleados y dejaba asistencias huérfanas."""
    hc1 = escribir_hc(tmp_path / "hc1.xlsx", [_fila("000000001", "Ana"), _fila("000000002", "Beto")])
    with sesion() as s:
        plan = empleados.planificar_importacion(s, empleados.leer_hc(hc1))
        assert len(plan.nuevos) == 2
        empleados.aplicar_importacion(s, plan, admin.id)
    with sesion() as s:
        ana = s.scalar(select(Empleado).where(Empleado.dui == "000000001"))
        asistencia.registrar_entrada(s, ana.id, admin, T(6, 0), fecha=LUNES)
        ana_id = ana.id

    # Nuevo HC: Ana cambia de ruta, Beto ya no está, entra Carla
    hc2 = escribir_hc(tmp_path / "hc2.xlsx", [_fila("000000001", "Ana", ruta="R9"), _fila("000000003", "Carla")])
    with sesion() as s:
        plan = empleados.planificar_importacion(s, empleados.leer_hc(hc2))
        assert len(plan.nuevos) == 1 and len(plan.desactivados) == 1
        assert plan.actualizados[0][2] == {"ruta": "R9"}
        empleados.aplicar_importacion(s, plan, admin.id)
    with sesion() as s:
        ana = s.get(Empleado, ana_id)
        assert ana.ruta == "R9" and ana.activo
        assert s.scalar(select(Asistencia).where(Asistencia.empleado_id == ana_id)).fecha == LUNES
        beto = s.scalar(select(Empleado).where(Empleado.dui == "000000002"))
        assert beto is not None and not beto.activo  # desactivado, no borrado

    # Reimportar el mismo archivo no cambia nada
    with sesion() as s:
        plan = empleados.planificar_importacion(s, empleados.leer_hc(hc2))
        assert (plan.nuevos, plan.actualizados, plan.desactivados) == ([], [], [])


def test_editar_valida_dui(sesion, admin, empleados_base):
    a, b, _ = empleados_base
    with sesion() as s, pytest.raises(ValueError, match="otro empleado"):
        empleados.editar(s, a, admin.id, dui="000000002")
    with sesion() as s, pytest.raises(ValueError, match="inválido"):
        empleados.editar(s, a, admin.id, dui="12ab")
    with sesion() as s:
        empleados.editar(s, a, admin.id, nombre="Ana María", pin="")
        assert s.get(Empleado, a).pin is None


def test_busquedas(sesion, empleados_base):
    with sesion() as s:
        assert empleados.por_dui(s, "00000000-1").nombre == "Ana"
        assert len(empleados.buscar(s, "r2")) == 2
        assert len(empleados.buscar(s, "000000003")) == 1
