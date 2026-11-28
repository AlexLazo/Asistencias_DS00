from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import func, select

from asistencias.models import DIM_RUTA, DIM_SUPERVISOR_HC, Asistencia, Auditoria, Empleado
from asistencias.services import ajustes, asistencia, reportes

from .conftest import LUNES


def test_prioridad_de_hora_limite():
    e = Empleado(ruta="R1", supervisor_hc="JOSE")
    reglas = {(DIM_RUTA, "R1"): "05:45", (DIM_SUPERVISOR_HC, "JOSE"): "06:30"}
    assert asistencia.resolver_hora_limite(e, "07:00", reglas, "08:00") == "05:45"
    del reglas[(DIM_RUTA, "R1")]
    assert asistencia.resolver_hora_limite(e, "07:00", reglas, "08:00") == "06:30"
    assert asistencia.resolver_hora_limite(e, "07:00", {}, "08:00") == "07:00"
    assert asistencia.resolver_hora_limite(e, None, {}, "08:00") == "08:00"


def test_estado_segun_regla_del_supervisor_hc(sesion, admin, supervisor, empleados_base):
    ana, beto, _ = empleados_base
    with sesion() as s:
        ajustes.guardar_horario(s, DIM_SUPERVISOR_HC, "JOSE", "06:30", admin.id)
    with sesion() as s:
        r1 = asistencia.registrar_entrada(s, ana, supervisor, "06:45", fecha=LUNES)
        r2 = asistencia.registrar_entrada(s, beto, supervisor, "06:45", fecha=LUNES)
    assert r1.estado == "tardanza"   # regla JOSE 06:30
    assert r2.estado == "presente"   # sin regla → hora base del supervisor 07:00
    with sesion() as s:
        a = s.scalar(select(Asistencia).where(Asistencia.empleado_id == ana))
        assert a.hora_limite_aplicada == "06:30" and a.origen == "manual"
        # la hora manual queda auditada
        assert s.scalar(select(func.count()).select_from(Auditoria)
                        .where(Auditoria.accion == "registro_hora_manual")) == 2


def test_limite_exacto_es_a_tiempo(sesion, supervisor, empleados_base):
    with sesion() as s:
        assert asistencia.registrar_entrada(s, empleados_base[0], supervisor, "07:00:00", fecha=LUNES).estado == "presente"


def test_no_se_registra_dos_veces(sesion, supervisor, empleados_base):
    with sesion() as s:
        assert asistencia.registrar_entrada(s, empleados_base[0], supervisor, "06:00", fecha=LUNES).ok
    with sesion() as s:
        r = asistencia.registrar_entrada(s, empleados_base[0], supervisor, "06:10", fecha=LUNES)
    assert not r.ok and "ya tiene registro" in r.mensaje


def test_lote(sesion, supervisor, empleados_base):
    with sesion() as s:
        assert asistencia.registrar_lote(s, empleados_base[:2], supervisor) == (2, 0)
    with sesion() as s:
        assert asistencia.registrar_lote(s, empleados_base, supervisor) == (1, 2)


def test_empleado_inactivo_no_se_registra(sesion, supervisor, empleados_base):
    with sesion() as s:
        s.get(Empleado, empleados_base[0]).activo = False
    with sesion() as s:
        assert not asistencia.registrar_entrada(s, empleados_base[0], supervisor).ok


def test_justificar_respeta_calendario_y_entradas(sesion, admin, empleados_base):
    ana = empleados_base[0]
    with sesion() as s:
        ajustes.agregar_feriado(s, LUNES + timedelta(days=1), "Feriado", admin.id)  # martes
        asistencia.registrar_entrada(s, ana, admin, "06:00", fecha=LUNES + timedelta(days=2))  # miércoles
    with sesion() as s:
        # lunes → domingo: 6 laborables (L-S) − 1 feriado = 5; uno ya tiene entrada
        hechos, omit = asistencia.justificar(s, ana, LUNES, LUNES + timedelta(days=6), "incapacidad", "", admin)
    assert (hechos, omit) == (4, 1)
    with sesion() as s:
        with pytest.raises(ValueError):
            asistencia.justificar(s, ana, LUNES, LUNES, "inventado", "", admin)


def test_anular_permisos(sesion, admin, supervisor, empleados_base):
    with sesion() as s:
        asistencia.registrar_entrada(s, empleados_base[0], admin)
        asistencia.registrar_entrada(s, empleados_base[1], supervisor)
        ids = {a.empleado_id: a.id for a in s.scalars(select(Asistencia)).all()}
    with sesion() as s, pytest.raises(PermissionError):
        asistencia.anular_registro(s, ids[empleados_base[0]], supervisor, "error")
    with sesion() as s, pytest.raises(ValueError, match="motivo"):
        asistencia.anular_registro(s, ids[empleados_base[1]], supervisor, "  ")
    with sesion() as s:
        asistencia.anular_registro(s, ids[empleados_base[1]], supervisor, "me equivoqué")
        asistencia.anular_registro(s, ids[empleados_base[0]], admin, "corrección")
    with sesion() as s:
        assert s.scalar(select(func.count()).select_from(Asistencia)) == 0
        assert s.scalar(select(func.count()).select_from(Auditoria).where(Auditoria.accion == "anular_registro")) == 2


def test_reportes_ausencias_contra_calendario(sesion, admin, empleados_base):
    ana, beto, carla = empleados_base
    sabado = LUNES + timedelta(days=5)
    with sesion() as s:
        ajustes.set_dias_laborables(s, [0, 1, 2, 3, 4], admin.id)  # L-V
        ajustes.agregar_feriado(s, LUNES + timedelta(days=4), "Viernes feriado", admin.id)
        for d in range(4):  # Ana: L-J a tiempo
            asistencia.registrar_entrada(s, ana, admin, "06:00", fecha=LUNES + timedelta(days=d))
        asistencia.registrar_entrada(s, beto, admin, "09:00", fecha=LUNES)  # tarde (límite admin 08:00)
        asistencia.registrar_entrada(s, beto, admin, "06:00", fecha=sabado)  # día no laborable
        asistencia.justificar(s, carla, LUNES, LUNES + timedelta(days=1), "permiso", "", admin)
    with sesion() as s:
        emp, n_lab = reportes.por_empleado(s, LUNES, LUNES + timedelta(days=6))
    assert n_lab == 4
    fila = emp.set_index("Nombre")
    assert fila.loc["Ana", "Ausencias"] == 0 and fila.loc["Ana", "A_tiempo"] == 4
    assert fila.loc["Beto", "Ausencias"] == 3 and fila.loc["Beto", "Tardanzas"] == 1
    assert fila.loc["Carla", "Ausencias"] == 2 and fila.loc["Carla", "Justificados"] == 2

    g = reportes.agrupar(emp, "ruta").set_index("Ruta")
    assert g.loc["R2", "Empleados"] == 2 and g.loc["R2", "Ausencias"] == 5
    assert g.loc["R1", "Puntualidad %"] == 100.0

    with sesion() as s:
        r = reportes.resumen_dia(s, LUNES)
        assert (r.a_tiempo, r.tardanzas, r.justificados, r.ausentes) == (1, 1, 1, 0)
        assert len(reportes.exportar_excel(s, LUNES, LUNES + timedelta(days=6))) > 1000
        assert reportes.top_tardanzas(s, LUNES, LUNES).iloc[0]["Nombre"] == "Beto"


def test_dias_previos_al_inicio_del_sistema_no_son_ausencias(sesion, admin, empleados_base):
    with sesion() as s:
        asistencia.registrar_entrada(s, empleados_base[0], admin, "06:00", fecha=LUNES)
    with sesion() as s:
        emp, n_lab = reportes.por_empleado(s, LUNES - timedelta(days=30), LUNES)
    assert n_lab == 1
    assert emp.set_index("Nombre").loc["Beto", "Ausencias"] == 1
