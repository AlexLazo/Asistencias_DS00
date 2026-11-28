"""Parámetros del sistema, reglas de horario y calendario laboral."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import DIMENSIONES_HORARIO, Feriado, HorarioRegla, Parametro
from ..timeutil import validar_hora_hhmm
from . import auditoria

# Lunes=0 … Domingo=6. Por defecto se trabaja de lunes a sábado.
DIAS_LABORABLES_DEFAULT = "0,1,2,3,4,5"
NOMBRES_DIA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


# ── Parámetros ────────────────────────────────────────────────────────────────

def get_parametro(s: Session, clave: str, defecto: str) -> str:
    p = s.get(Parametro, clave)
    return p.valor if p else defecto


def set_parametro(s: Session, clave: str, valor: str, por: int | None = None) -> None:
    p = s.get(Parametro, clave)
    anterior = p.valor if p else None
    if p:
        p.valor = valor
    else:
        s.add(Parametro(clave=clave, valor=valor))
    if anterior != valor:
        auditoria.registrar(s, por, "parametro", "parametro", clave, {"antes": anterior, "ahora": valor})


def hora_limite_default(s: Session) -> str:
    return get_parametro(s, "hora_limite_default", get_settings().hora_limite_default)


def dias_laborables(s: Session) -> list[int]:
    raw = get_parametro(s, "dias_laborables", DIAS_LABORABLES_DEFAULT)
    return sorted({int(x) for x in raw.split(",") if x.strip().isdigit() and 0 <= int(x) <= 6})


def set_dias_laborables(s: Session, dias: list[int], por: int | None = None) -> None:
    if not dias:
        raise ValueError("Selecciona al menos un día laborable.")
    set_parametro(s, "dias_laborables", ",".join(str(d) for d in sorted(set(dias))), por)


# ── Calendario ────────────────────────────────────────────────────────────────

def listar_feriados(s: Session) -> pd.DataFrame:
    rows = s.execute(select(Feriado.fecha, Feriado.descripcion).order_by(Feriado.fecha)).all()
    return pd.DataFrame(rows, columns=["fecha", "descripcion"])


def agregar_feriado(s: Session, fecha: date, descripcion: str, por: int | None = None) -> None:
    f = s.get(Feriado, fecha)
    if f:
        f.descripcion = descripcion.strip()
    else:
        s.add(Feriado(fecha=fecha, descripcion=descripcion.strip()))
    auditoria.registrar(s, por, "agregar_feriado", "feriado", fecha, descripcion)


def eliminar_feriado(s: Session, fecha: date, por: int | None = None) -> None:
    f = s.get(Feriado, fecha)
    if f:
        s.delete(f)
        auditoria.registrar(s, por, "eliminar_feriado", "feriado", fecha)


def fechas_laborables(s: Session, desde: date, hasta: date) -> list[date]:
    """Días laborables entre dos fechas (inclusive), sin feriados."""
    if hasta < desde:
        return []
    dias = set(dias_laborables(s))
    feriados = set(
        s.scalars(select(Feriado.fecha).where(Feriado.fecha >= desde, Feriado.fecha <= hasta)).all()
    )
    out, d = [], desde
    while d <= hasta:
        if d.weekday() in dias and d not in feriados:
            out.append(d)
        d += timedelta(days=1)
    return out


# ── Reglas de horario ─────────────────────────────────────────────────────────

def listar_horarios(s: Session) -> pd.DataFrame:
    rows = s.execute(
        select(HorarioRegla.id, HorarioRegla.dimension, HorarioRegla.valor, HorarioRegla.hora_limite)
        .order_by(HorarioRegla.dimension, HorarioRegla.valor)
    ).all()
    return pd.DataFrame(rows, columns=["id", "dimension", "valor", "hora_limite"])


def mapa_horarios(s: Session) -> dict[tuple[str, str], str]:
    return {
        (r.dimension, r.valor): r.hora_limite
        for r in s.scalars(select(HorarioRegla)).all()
    }


def guardar_horario(s: Session, dimension: str, valor: str, hora: str, por: int | None = None) -> None:
    if dimension not in DIMENSIONES_HORARIO:
        raise ValueError(f"Dimensión inválida: {dimension}")
    valor = valor.strip()
    if not valor:
        raise ValueError("Selecciona un valor.")
    hora = validar_hora_hhmm(hora)
    r = s.scalar(select(HorarioRegla).where(HorarioRegla.dimension == dimension, HorarioRegla.valor == valor))
    if r:
        r.hora_limite = hora
    else:
        s.add(HorarioRegla(dimension=dimension, valor=valor, hora_limite=hora))
    auditoria.registrar(s, por, "guardar_horario", "horario", f"{dimension}:{valor}", hora)


def eliminar_horario(s: Session, regla_id: int, por: int | None = None) -> None:
    r = s.get(HorarioRegla, regla_id)
    if r:
        auditoria.registrar(s, por, "eliminar_horario", "horario", f"{r.dimension}:{r.valor}")
        s.delete(r)
