"""Reportes y análisis por periodo."""

from __future__ import annotations

from datetime import timedelta

import streamlit as st

from ...db import session_scope
from ...services import reportes
from ...timeutil import hoy
from .. import charts, state
from ..components import ESTADO_ETIQUETA, cabecera, sep

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _excel(desde, hasta):
    def generar() -> bytes:
        with session_scope() as s:
            return reportes.exportar_excel(s, desde, hasta)
    return generar


def _plot(fig, vacio: str = "Sin datos para el periodo.") -> None:
    if fig:
        st.plotly_chart(fig, width="stretch")
    else:
        st.info(vacio)


def _tab_grupo(emp, dimension: str, extra_treemap: bool = False) -> None:
    col = reportes.DIMENSIONES[dimension]
    g = reportes.agrupar(emp, dimension)
    if dimension == "contratista":
        g = g[~g[col].isin(["", "0"])]
    g_reg = g[g["Registros"] > 0]
    if g_reg.empty:
        st.info("Sin registros para el periodo.")
        return
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Registros a tiempo vs tardanzas")
        _plot(charts.barras_apiladas_h(g_reg, col))
    with c2:
        if extra_treemap:
            st.markdown("#### Distribución de empleados")
            _plot(charts.treemap(g, col, "Empleados"))
        else:
            st.markdown(f"#### % Puntualidad por {col.lower()}")
            _plot(charts.puntualidad(g_reg, col))
    sep()
    st.dataframe(g, width="stretch", hide_index=True)


def render() -> None:
    cabecera("📊", "Reportes y Análisis", "Estadísticas por periodo, ruta, contratista y supervisor")

    c1, c2, c3 = st.columns([2, 2, 1])
    desde = c1.date_input("Desde:", value=hoy() - timedelta(days=30), format="DD/MM/YYYY")
    hasta = c2.date_input("Hasta:", value=hoy(), format="DD/MM/YYYY")
    if hasta < desde:
        st.error("La fecha final es anterior a la inicial.")
        return
    if (hasta - desde).days > 366:
        st.error("El periodo máximo es de un año.")
        return
    with c3:
        sep(26)
        st.download_button("📥 Exportar Excel", data=_excel(desde, hasta), on_click="ignore",
                           file_name=f"reporte_{desde}_{hasta}.xlsx", mime=XLSX,
                           type="primary", width="stretch")
    sep()

    with st.spinner("Calculando…"):
        d = state.reporte(desde, hasta)
    emp, reg, n_lab = d["por_empleado"], d["registros"], d["dias_laborables"]
    entradas = reg[reg["estado"].isin(["presente", "tardanza"])]
    a_tiempo = int((entradas["estado"] == "presente").sum())
    tard = int((entradas["estado"] == "tardanza").sum())
    total = a_tiempo + tard
    ausencias = int(emp["Ausencias"].sum()) if not emp.empty else 0
    justif = int((reg["estado"] == "justificado").sum())
    punt = round(a_tiempo / total * 100, 1) if total else 0
    asist = round(total / (total + ausencias) * 100, 1) if (total + ausencias) else 0

    t1, t2, t3, t4, t5, t6, t7 = st.tabs([
        "📈 Tendencia", "👤 Por Supervisor", "🚌 Por Ruta", "🏢 Por Contratista",
        "🙋 Por Empleado", "📋 Detalle", "🏆 Ranking",
    ])

    with t1:
        m = st.columns(5)
        m[0].metric("Entradas", total)
        m[1].metric("A tiempo", a_tiempo)
        m[2].metric("Tardanzas", tard)
        m[3].metric("Puntualidad", f"{punt}%")
        m[4].metric("Asistencia", f"{asist}%",
                    help=f"Entradas ÷ (entradas + ausencias) en {n_lab} días laborables. "
                         f"Justificados: {justif}.")
        sep()
        st.markdown("#### 📈 Asistencia diaria")
        _plot(charts.tendencia_diaria(d["tendencia"], alto=390), "Sin registros para el periodo seleccionado.")
        sep()
        st.markdown("#### 🕐 Distribución horaria de llegadas")
        _plot(charts.distribucion_horaria(reportes.distribucion_horaria(reg)))

    with t2:
        _tab_grupo(emp, "supervisor_hc")
    with t3:
        _tab_grupo(emp, "ruta")
    with t4:
        _tab_grupo(emp, "contratista", extra_treemap=True)

    with t5:
        st.caption(f"Ausencias calculadas sobre {n_lab} días laborables (sin feriados, hasta hoy).")
        orden = st.selectbox("Ordenar por:", ["Ausencias", "Tardanzas", "A_tiempo", "Nombre"], key="pe_orden")
        st.dataframe(emp.drop(columns="empleado_id").sort_values(orden, ascending=orden == "Nombre"),
                     width="stretch", hide_index=True)

    with t6:
        if reg.empty:
            st.info("Sin registros para el periodo.")
        else:
            f1, f2, f3 = st.columns(3)
            rf = f1.selectbox("Ruta:", ["Todas"] + sorted(reg["ruta"].dropna().unique()), key="det_ruta")
            cf = f2.selectbox("Contratista:", ["Todos"] + sorted(reg["contratista"].dropna().unique()), key="det_cont")
            ef = f3.selectbox("Estado:", ["Todos", "presente", "tardanza", "justificado"], key="det_est")
            det = reg
            if rf != "Todas":
                det = det[det["ruta"] == rf]
            if cf != "Todos":
                det = det[det["contratista"] == cf]
            if ef != "Todos":
                det = det[det["estado"] == ef]
            ds = det[["fecha", "nombre", "ruta", "contratista", "dui", "hora_entrada", "estado",
                      "motivo", "hora_limite", "origen", "registrado_por"]].copy()
            ds["estado"] = ds["estado"].map(ESTADO_ETIQUETA)
            ds.columns = ["Fecha", "Nombre", "Ruta", "Contratista", "DUI", "Hora", "Estado",
                          "Motivo", "Hora límite", "Origen", "Registrado por"]
            st.caption(f"{len(ds)} registros con los filtros aplicados")
            st.dataframe(ds, width="stretch", hide_index=True)

    with t7:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### ⏰ Top 10 — Más tardanzas")
            top = d["top_tardanzas"]
            if top.empty:
                st.success("Sin tardanzas en el periodo.")
            else:
                _plot(charts.ranking_tardanzas(top))
                st.dataframe(top, width="stretch", hide_index=True)
        with c2:
            st.markdown("#### 📅 Asistencia por día de la semana")
            _plot(charts.por_dia_semana(reportes.por_dia_semana(reg)))
