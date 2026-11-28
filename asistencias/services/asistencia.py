"""Registro de asistencia, justificaciones y correcciones."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time

import pandas as pd
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import (
    DIM_RUTA,
    DIM_SUPERVISOR_HC,
    JUSTIFICADO,
    MOTIVOS_JUSTIFICACION,
    PRESENTE,
    TARDANZA,
    Asistencia,
    Empleado,
    Usuario,
)
from ..timeutil import ahora, hoy, parse_hora
from . import ajustes, auditoria
from .auth import UsuarioActual


@dataclass(frozen=True)
class Resultado:
    ok: bool
    mensaje: str
    estado: str | None = None


# ── Reglas ────────────────────────────────────────────────────────────────────

def resolver_hora_limite(
    empleado: Empleado,
    usuario_hora_limite: str | None,
    horarios: dict[tuple[str, str], str],
    default: str,
) -> str:
    """
    Prioridad de la hora límite:
      1. Regla por ruta del empleado
      2. Regla por supervisor del HC del empleado
      3. Hora límite del usuario que registra
      4. Valor por defecto del sistema
    """
    return (
        horarios.get((DIM_RUTA, empleado.ruta))
        or horarios.get((DIM_SUPERVISOR_HC, empleado.supervisor_hc))
        or usuario_hora_limite
        or default
    )


def calcular_estado(hora_entrada: time, hora_limite: str) -> str:
    return PRESENTE if hora_entrada <= parse_hora(hora_limite) else TARDANZA


class _Contexto:
    """Precarga reglas para registrar muchos empleados con pocas consultas."""

    def __init__(self, s: Session):
        self.horarios = ajustes.mapa_horarios(s)
        self.default = ajustes.hora_limite_default(s)

    def limite(self, emp: Empleado, usuario: UsuarioActual) -> str:
        return resolver_hora_limite(emp, usuario.hora_limite, self.horarios, self.default)


# ── Registro de entrada ───────────────────────────────────────────────────────

def _registrar(
    s: Session,
    ctx: _Contexto,
    emp: Empleado | None,
    usuario: UsuarioActual,
    fecha: date,
    hora: time,
    origen: str,
) -> Resultado:
    if emp is None or not emp.activo:
        return Resultado(False, "Empleado no encontrado o inactivo.")
    existente = s.scalar(
        select(Asistencia).where(Asistencia.empleado_id == emp.id, Asistencia.fecha == fecha)
    )
    if existente:
        return Resultado(False, f"⚠️ {emp.nombre} ya tiene registro hoy ({existente.estado}).", existente.estado)

    limite = ctx.limite(emp, usuario)
    estado = calcular_estado(hora, limite)
    registro = Asistencia(
        empleado_id=emp.id, fecha=fecha, hora_entrada=hora, estado=estado,
        hora_limite_aplicada=limite, origen=origen, registrado_por=usuario.id,
    )
    try:
        with s.begin_nested():  # savepoint: un choque concurrente no tumba la transacción
            s.add(registro)
            s.flush()
    except IntegrityError:
        return Resultado(False, f"⚠️ {emp.nombre} ya fue registrado por otro usuario.", None)

    icono = "✅" if estado == PRESENTE else "⏰"
    return Resultado(True, f"{icono} {emp.nombre} — {hora.strftime('%H:%M')} — {estado.upper()}", estado)


def registrar_entrada(
    s: Session,
    empleado_id: int,
    usuario: UsuarioActual,
    hora=None,
    fecha: date | None = None,
) -> Resultado:
    """Registra la entrada de hoy. `hora` = None usa la hora actual."""
    manual = hora is not None
    h = parse_hora(hora) if manual else ahora().time().replace(microsecond=0)
    res = _registrar(s, _Contexto(s), s.get(Empleado, empleado_id), usuario,
                     fecha or hoy(), h, "manual" if manual else "actual")
    if res.ok and manual:
        auditoria.registrar(s, usuario.id, "registro_hora_manual", "empleado", empleado_id,
                            {"hora": h.strftime("%H:%M:%S")})
    return res


def registrar_lote(s: Session, empleado_ids: list[int], usuario: UsuarioActual) -> tuple[int, int]:
    """Registra varios empleados con la hora actual. Devuelve (registrados, omitidos)."""
    ctx = _Contexto(s)
    fecha, h = hoy(), ahora().time().replace(microsecond=0)
    ok = omit = 0
    empleados = {e.id: e for e in s.scalars(select(Empleado).where(Empleado.id.in_(empleado_ids))).all()}
    for eid in empleado_ids:
        r = _registrar(s, ctx, empleados.get(eid), usuario, fecha, h, "lote")
        ok, omit = (ok + 1, omit) if r.ok else (ok, omit + 1)
    return ok, omit


def ids_con_registro(s: Session, fecha: date) -> set[int]:
    """Empleados con cualquier registro en la fecha (incluye justificados)."""
    return set(s.scalars(select(Asistencia.empleado_id).where(Asistencia.fecha == fecha)).all())


# ── Justificaciones ───────────────────────────────────────────────────────────

def justificar(
    s: Session,
    empleado_id: int,
    desde: date,
    hasta: date,
    motivo: str,
    observaciones: str,
    usuario: UsuarioActual,
) -> tuple[int, int]:
    """
    Marca como justificados los días laborables del rango que no tengan
    entrada registrada. Devuelve (días justificados, días omitidos).
    """
    if motivo not in MOTIVOS_JUSTIFICACION:
        raise ValueError("Motivo inválido.")
    if hasta < desde:
        raise ValueError("La fecha final es anterior a la inicial.")
    if (hasta - desde).days > 120:
        raise ValueError("El rango máximo es de 120 días.")
    emp = s.get(Empleado, empleado_id)
    if emp is None:
        raise ValueError("Empleado no encontrado.")

    existentes = {
        a.fecha: a
        for a in s.scalars(
            select(Asistencia).where(
                Asistencia.empleado_id == empleado_id, Asistencia.fecha >= desde, Asistencia.fecha <= hasta
            )
        ).all()
    }
    hechos = omitidos = 0
    for f in ajustes.fechas_laborables(s, desde, hasta):
        a = existentes.get(f)
        if a and a.estado != JUSTIFICADO:
            omitidos += 1
            continue
        if a:
            a.motivo, a.observaciones, a.registrado_por = motivo, observaciones.strip() or None, usuario.id
        else:
            s.add(Asistencia(
                empleado_id=empleado_id, fecha=f, hora_entrada=None, estado=JUSTIFICADO,
                motivo=motivo, observaciones=observaciones.strip() or None,
                origen="justificacion", registrado_por=usuario.id,
            ))
        hechos += 1
    auditoria.registrar(s, usuario.id, "justificar", "empleado", empleado_id,
                        {"desde": desde, "hasta": hasta, "motivo": motivo, "dias": hechos})
    return hechos, omitidos


# ── Correcciones ──────────────────────────────────────────────────────────────

def anular_registro(s: Session, asistencia_id: int, usuario: UsuarioActual, motivo: str) -> None:
    """
    Elimina un registro dejando constancia en la auditoría.
    Un supervisor solo puede anular lo que él registró hoy; el admin, todo.
    """
    a = s.get(Asistencia, asistencia_id)
    if a is None:
        raise ValueError("Registro no encontrado.")
    if not usuario.es_admin and (a.registrado_por != usuario.id or a.fecha != hoy()):
        raise PermissionError("Solo puedes anular registros que hiciste hoy.")
    if not motivo.strip():
        raise ValueError("Indica el motivo de la anulación.")
    auditoria.registrar(s, usuario.id, "anular_registro", "asistencia", a.id, {
        "empleado_id": a.empleado_id, "fecha": a.fecha, "hora": a.hora_entrada,
        "estado": a.estado, "motivo": motivo.strip(),
    })
    s.delete(a)


def registros_del_dia(s: Session, fecha: date) -> pd.DataFrame:
    rows = s.execute(
        select(
            Asistencia.id, Empleado.id, Empleado.nombre, Empleado.ruta, Empleado.contratista,
            Asistencia.hora_entrada, Asistencia.estado, Asistencia.motivo,
            Asistencia.origen, Usuario.usuario, Asistencia.registrado_por,
        )
        .join(Empleado, Empleado.id == Asistencia.empleado_id)
        .outerjoin(Usuario, Usuario.id == Asistencia.registrado_por)
        .where(Asistencia.fecha == fecha)
        .order_by(Asistencia.hora_entrada.desc())
    ).all()
    return pd.DataFrame(rows, columns=[
        "asistencia_id", "empleado_id", "nombre", "ruta", "contratista",
        "hora_entrada", "estado", "motivo", "origen", "registrado_por_usuario", "registrado_por",
    ])
