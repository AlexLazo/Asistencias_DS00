"""Dashboard: resumen del día."""

from __future__ import annotations

from datetime import timedelta

import streamlit as st

from ...db import session_scope
from ...services import reportes
from ...services.asistencia import registros_del_dia
from ...timeutil import hoy
from .. import charts, state
from ..components import ESTADO_ETIQUETA, aviso_vacio, barra_progreso, cabecera, sep


def render() -> None:
    dia = hoy()
    cabecera("📊", "Dashboard", f"Resumen del día — {dia.strftime('%d/%m/%Y')}")

    with session_scope() as s:
        r = reportes.resumen_dia(s, dia)
        df_aus = reportes.ausentes_del_dia(s, dia)
        df_hoy = registros_del_dia(s, dia)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Empleados", r.total)
    pct = lambda n: f"{n / r.total * 100:.0f}% del total" if r.total else None  # noqa: E731
    c2.metric("Presentes Hoy", r.presentes, delta=pct(r.presentes), delta_arrow="off",
              delta_color="green" if r.pct_asistencia >= 80 else "orange")
    c3.metric("Ausentes Hoy", r.ausentes, delta=pct(r.ausentes) if r.ausentes else "Ninguno",
              delta_arrow="off", delta_color="red" if r.ausentes else "green")
    c4.metric("Tardanzas", r.tardanzas, delta=pct(r.tardanzas) if r.tardanzas else "Sin tardanzas",
              delta_arrow="off", delta_color="orange" if r.tardanzas else "green")
    sep()

    chips = [(f"✅ {r.a_tiempo} a tiempo", "#10B981"), (f"⏰ {r.tardanzas} tardanzas", "#F59E0B"),
             (f"❌ {r.ausentes} ausentes", "#EF4444")]
    if r.justificados:
        chips.append((f"🩺 {r.justificados} justificados", "#8B5CF6"))
    barra_progreso("Tasa de asistencia hoy", f"{r.presentes} de {r.total} empleados registrados",
                   r.pct_asistencia, chips)

    datos = state.reporte(dia - timedelta(days=6), dia)
    col_t, col_a = st.columns([3, 2])
    with col_t:
        st.markdown("#### 📈 Tendencia — Últimos 7 días")
        fig = charts.tendencia_diaria(datos["tendencia"], alto=270)
        if fig:
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Sin datos de los últimos 7 días.")
    with col_a:
        st.markdown(f"#### ❌ Ausentes hoy ({len(df_aus)})")
        if df_aus.empty:
            aviso_vacio("🎉", "Todos presentes")
        else:
            st.dataframe(df_aus, width="stretch", hide_index=True, height=min(270, 42 + 35 * len(df_aus)))
    sep()

    # Gráficas por grupo con datos del día (no del histórico completo)
    emp_hoy = state.reporte(dia, dia)["por_empleado"]
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 🚌 Registros de hoy por Ruta")
        fig = charts.barras_apiladas_h(reportes.agrupar(emp_hoy, "ruta"), "Ruta", alto=300)
        if fig:
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Sin registros aún.")
    with col2:
        st.markdown("#### 🏢 Empleados por Contratista")
        g = reportes.agrupar(emp_hoy, "contratista")
        g = g[~g["Contratista"].isin(["", "0", "Sin asignar"])]
        fig2 = charts.treemap(g, "Contratista", "Empleados", alto=300)
        if fig2:
            st.plotly_chart(fig2, width="stretch")
        else:
            st.info("Sin datos de contratistas.")

    st.markdown(f"#### 📋 Registros de hoy ({len(df_hoy)})")
    if df_hoy.empty:
        st.info("Aún no hay registros de entrada para hoy.")
    else:
        ds = df_hoy[["nombre", "ruta", "contratista", "hora_entrada", "estado", "registrado_por_usuario"]].copy()
        ds["hora_entrada"] = ds["hora_entrada"].map(lambda h: h.strftime("%H:%M") if h else "—")
        ds["estado"] = ds["estado"].map(ESTADO_ETIQUETA)
        ds.columns = ["Nombre", "Ruta", "Contratista", "Hora", "Estado", "Registrado por"]
        st.dataframe(ds, width="stretch", hide_index=True)
