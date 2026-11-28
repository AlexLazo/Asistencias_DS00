"""
Consultas de reportes. Las agregaciones pesadas se hacen en SQL (por
empleado / por día); pandas solo combina resultados ya reducidos.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from io import BytesIO

import pandas as pd
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..models import JUSTIFICADO, PRESENTE, TARDANZA, Asistencia, Empleado, Usuario
from ..timeutil import hoy
from . import ajustes

DIMENSIONES = {"ruta": "Ruta", "contratista": "Contratista", "supervisor_hc": "Supervisor"}


def _hora_str(v) -> str | None:
    return v.strftime("%H:%M:%S") if v is not None and hasattr(v, "strftime") else (v or None)


# ── Resumen del día ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ResumenDia:
    total: int
    a_tiempo: int
    tardanzas: int
    justificados: int

    @property
    def presentes(self) -> int:
        return self.a_tiempo + self.tardanzas

    @property
    def ausentes(self) -> int:
        return max(0, self.total - self.presentes - self.justificados)

    @property
    def pct_asistencia(self) -> float:
        base = self.total - self.justificados
        return round(self.presentes / base * 100, 1) if base > 0 else 0.0


def resumen_dia(s: Session, fecha: date) -> ResumenDia:
    total = s.scalar(select(func.count()).select_from(Empleado).where(Empleado.activo.is_(True))) or 0
    conteo = dict(
        s.execute(
            select(Asistencia.estado, func.count())
            .join(Empleado, Empleado.id == Asistencia.empleado_id)
            .where(Asistencia.fecha == fecha, Empleado.activo.is_(True))
            .group_by(Asistencia.estado)
        ).all()
    )
    return ResumenDia(total, conteo.get(PRESENTE, 0), conteo.get(TARDANZA, 0), conteo.get(JUSTIFICADO, 0))


def ausentes_del_dia(s: Session, fecha: date) -> pd.DataFrame:
    sub = select(Asistencia.empleado_id).where(Asistencia.fecha == fecha)
    rows = s.execute(
        select(Empleado.nombre, Empleado.ruta, Empleado.contratista, Empleado.supervisor_hc)
        .where(Empleado.activo.is_(True), Empleado.id.not_in(sub))
        .order_by(Empleado.ruta, Empleado.nombre)
    ).all()
    return pd.DataFrame(rows, columns=["Nombre", "Ruta", "Contratista", "Supervisor"])


# ── Detalle ───────────────────────────────────────────────────────────────────

def registros(s: Session, desde: date, hasta: date) -> pd.DataFrame:
    """Todos los registros del periodo con datos del empleado."""
    rows = s.execute(
        select(
            Asistencia.id, Asistencia.fecha, Empleado.id, Empleado.nombre, Empleado.dui,
            Empleado.ruta, Empleado.contratista, Empleado.supervisor_hc,
            Asistencia.hora_entrada, Asistencia.estado, Asistencia.motivo,
            Asistencia.hora_limite_aplicada, Asistencia.origen, Usuario.usuario,
        )
        .join(Empleado, Empleado.id == Asistencia.empleado_id)
        .outerjoin(Usuario, Usuario.id == Asistencia.registrado_por)
        .where(Asistencia.fecha >= desde, Asistencia.fecha <= hasta)
        .order_by(Asistencia.fecha.desc(), Empleado.ruta, Empleado.nombre)
    ).all()
    df = pd.DataFrame(rows, columns=[
        "asistencia_id", "fecha", "empleado_id", "nombre", "dui", "ruta", "contratista",
        "supervisor_hc", "hora_entrada", "estado", "motivo", "hora_limite", "origen", "registrado_por",
    ])
    df["hora_entrada"] = df["hora_entrada"].map(_hora_str)
    return df


# ── Por empleado / por grupo ──────────────────────────────────────────────────

def por_empleado(s: Session, desde: date, hasta: date) -> tuple[pd.DataFrame, int]:
    """
    Conteos por empleado activo en el periodo y ausencias contra el
    calendario laboral (días laborables desde que el sistema tiene registros
    hasta hoy, sin feriados).
    Devuelve (DataFrame, número de días laborables considerados).
    """
    # Los días anteriores al primer registro del sistema no cuentan como
    # ausencias (evita inflarlas cuando el sistema entra en uso a mitad de periodo).
    inicio_operacion = s.scalar(select(func.min(Asistencia.fecha)))
    inicio = max(desde, inicio_operacion) if inicio_operacion else hasta + timedelta(days=1)
    laborables = ajustes.fechas_laborables(s, inicio, min(hasta, hoy()))
    n_lab = len(laborables)

    en_periodo = (Asistencia.fecha >= desde) & (Asistencia.fecha <= hasta)
    def _cuenta(cond):
        return func.coalesce(func.sum(case((cond, 1), else_=0)), 0)

    cubiertos = _cuenta(Asistencia.fecha.in_(laborables)) if laborables else func.coalesce(func.sum(0), 0)
    q = (
        select(
            Empleado.id, Empleado.nombre, Empleado.dui, Empleado.ruta,
            Empleado.contratista, Empleado.supervisor_hc,
            _cuenta(Asistencia.estado == PRESENTE),
            _cuenta(Asistencia.estado == TARDANZA),
            _cuenta(Asistencia.estado == JUSTIFICADO),
            cubiertos,
        )
        .outerjoin(Asistencia, (Asistencia.empleado_id == Empleado.id) & en_periodo)
        .where(Empleado.activo.is_(True))
        .group_by(Empleado.id, Empleado.nombre, Empleado.dui, Empleado.ruta,
                  Empleado.contratista, Empleado.supervisor_hc)
        .order_by(Empleado.nombre)
    )
    df = pd.DataFrame(s.execute(q).all(), columns=[
        "empleado_id", "Nombre", "DUI", "Ruta", "Contratista", "Supervisor",
        "A_tiempo", "Tardanzas", "Justificados", "_cubiertos",
    ])
    for c in ("A_tiempo", "Tardanzas", "Justificados", "_cubiertos"):
        df[c] = df[c].astype(int)
    df["Ausencias"] = (n_lab - df["_cubiertos"]).clip(lower=0)
    df = df.drop(columns="_cubiertos")
    df["Supervisor"] = df["Supervisor"].replace("", "Sin asignar")
    return df, n_lab


def agrupar(df_emp: pd.DataFrame, dimension: str) -> pd.DataFrame:
    """Agrupa el resultado de `por_empleado` por Ruta / Contratista / Supervisor."""
    col = DIMENSIONES[dimension]
    if df_emp.empty:
        return pd.DataFrame(columns=[col, "Empleados", "Registros", "A_tiempo", "Tardanzas",
                                     "Justificados", "Ausencias", "Puntualidad %", "Asistencia %"])
    g = (
        df_emp.assign(**{col: df_emp[col].replace("", "Sin asignar")})
        .groupby(col, as_index=False)
        .agg(Empleados=("empleado_id", "count"), A_tiempo=("A_tiempo", "sum"),
             Tardanzas=("Tardanzas", "sum"), Justificados=("Justificados", "sum"),
             Ausencias=("Ausencias", "sum"))
    )
    g["Registros"] = g["A_tiempo"] + g["Tardanzas"]
    g["Puntualidad %"] = (g["A_tiempo"] / g["Registros"].where(g["Registros"] > 0) * 100).round(1).fillna(0)
    base = g["Registros"] + g["Ausencias"]
    g["Asistencia %"] = (g["Registros"] / base.where(base > 0) * 100).round(1).fillna(0)
    return g[[col, "Empleados", "Registros", "A_tiempo", "Tardanzas", "Justificados",
              "Ausencias", "Puntualidad %", "Asistencia %"]].sort_values(col)


# ── Series de tiempo ──────────────────────────────────────────────────────────

def tendencia(s: Session, desde: date, hasta: date) -> pd.DataFrame:
    rows = s.execute(
        select(Asistencia.fecha, Asistencia.estado, func.count())
        .where(Asistencia.fecha >= desde, Asistencia.fecha <= hasta)
        .group_by(Asistencia.fecha, Asistencia.estado)
    ).all()
    df = pd.DataFrame(rows, columns=["fecha", "estado", "n"])
    if df.empty:
        return pd.DataFrame(columns=["fecha", PRESENTE, TARDANZA, JUSTIFICADO])
    out = df.pivot_table(index="fecha", columns="estado", values="n", aggfunc="sum", fill_value=0).reset_index()
    out.columns.name = None
    for c in (PRESENTE, TARDANZA, JUSTIFICADO):
        if c not in out.columns:
            out[c] = 0
    out["fecha"] = pd.to_datetime(out["fecha"])
    return out.sort_values("fecha")[["fecha", PRESENTE, TARDANZA, JUSTIFICADO]]


def distribucion_horaria(df_registros: pd.DataFrame) -> pd.DataFrame:
    d = df_registros[df_registros["hora_entrada"].notna()]
    if d.empty:
        return pd.DataFrame(columns=["Hora", "A_tiempo", "Tardanzas"])
    d = d.assign(Hora=d["hora_entrada"].str.slice(0, 2).astype(int))
    out = (
        d.groupby("Hora")
        .agg(A_tiempo=("estado", lambda x: int((x == PRESENTE).sum())),
             Tardanzas=("estado", lambda x: int((x == TARDANZA).sum())))
        .reset_index()
    )
    return out


def por_dia_semana(df_registros: pd.DataFrame) -> pd.DataFrame:
    d = df_registros[df_registros["estado"].isin([PRESENTE, TARDANZA])]
    if d.empty:
        return pd.DataFrame(columns=["dia_num", "dia", PRESENTE, TARDANZA])
    d = d.assign(dia_num=pd.to_datetime(d["fecha"]).dt.dayofweek)
    out = d.pivot_table(index="dia_num", columns="estado", values="asistencia_id",
                        aggfunc="count", fill_value=0).reset_index()
    out.columns.name = None
    for c in (PRESENTE, TARDANZA):
        if c not in out.columns:
            out[c] = 0
    out["dia"] = out["dia_num"].map(dict(enumerate(ajustes.NOMBRES_DIA)))
    return out.sort_values("dia_num")


def top_tardanzas(s: Session, desde: date, hasta: date, top: int = 10) -> pd.DataFrame:
    rows = s.execute(
        select(Empleado.nombre, Empleado.ruta, Empleado.contratista, func.count(), func.max(Asistencia.fecha))
        .join(Empleado, Empleado.id == Asistencia.empleado_id)
        .where(Asistencia.estado == TARDANZA, Asistencia.fecha >= desde, Asistencia.fecha <= hasta)
        .group_by(Empleado.id, Empleado.nombre, Empleado.ruta, Empleado.contratista)
        .order_by(func.count().desc(), Empleado.nombre)
        .limit(top)
    ).all()
    return pd.DataFrame(rows, columns=["Nombre", "Ruta", "Contratista", "Tardanzas", "Última vez"])


# ── Exportación ───────────────────────────────────────────────────────────────

def exportar_excel(s: Session, desde: date, hasta: date) -> bytes:
    det = registros(s, desde, hasta)
    det_x = det.drop(columns=["asistencia_id", "empleado_id"]).rename(columns={
        "fecha": "Fecha", "nombre": "Nombre", "dui": "DUI", "ruta": "Ruta", "contratista": "Contratista",
        "supervisor_hc": "Supervisor", "hora_entrada": "Hora", "estado": "Estado", "motivo": "Motivo",
        "hora_limite": "Hora límite", "origen": "Origen", "registrado_por": "Registrado por",
    })
    emp, n_lab = por_empleado(s, desde, hasta)
    resumen = pd.DataFrame({
        "Concepto": ["Desde", "Hasta", "Días laborables considerados", "Empleados activos",
                     "Registros a tiempo", "Tardanzas", "Justificados", "Ausencias"],
        "Valor": [desde.isoformat(), hasta.isoformat(), n_lab, len(emp),
                  int(emp["A_tiempo"].sum()), int(emp["Tardanzas"].sum()),
                  int(emp["Justificados"].sum()), int(emp["Ausencias"].sum())],
    })
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        resumen.to_excel(w, sheet_name="Resumen", index=False)
        det_x.to_excel(w, sheet_name="Asistencias", index=False)
        emp.drop(columns="empleado_id").to_excel(w, sheet_name="Por_Empleado", index=False)
        for dim, hoja in (("ruta", "Por_Ruta"), ("contratista", "Por_Contratista"), ("supervisor_hc", "Por_Supervisor")):
            agrupar(emp, dim).to_excel(w, sheet_name=hoja, index=False)
    return buf.getvalue()
