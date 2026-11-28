"""Gestión de empleados e importación del HC."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ...db import session_scope
from ...services import empleados
from .. import charts, state
from ..components import cabecera, sep

COLS_VISTA = {"nombre": "Nombre", "supervisor_hc": "Supervisor", "ruta": "Ruta", "tipo_ruta": "Tipo ruta",
              "posicion": "Puesto", "contratista": "Contratista", "dui": "DUI", "pin": "PIN"}


def _tab_listado() -> None:
    df = state.emp_activos()
    if df.empty:
        st.info("No hay empleados cargados.")
        return
    c = st.columns(4)
    c[0].metric("Total activos", len(df))
    c[1].metric("Rutas", df["ruta"].nunique())
    c[2].metric("Contratistas", df["contratista"].nunique())
    c[3].metric("Con PIN", int(df["pin"].notna().sum()))
    sep()
    f1, f2, f3 = st.columns(3)
    fr = f1.selectbox("Ruta:", ["Todas"] + sorted(df["ruta"].unique()), key="emp_ruta")
    fc = f2.selectbox("Contratista:", ["Todos"] + sorted(df["contratista"].unique()), key="emp_cont")
    fs = f3.selectbox("Supervisor:", ["Todos"] + sorted(df["supervisor_hc"].unique()), key="emp_sv")
    v = df
    if fr != "Todas":
        v = v[v["ruta"] == fr]
    if fc != "Todos":
        v = v[v["contratista"] == fc]
    if fs != "Todos":
        v = v[v["supervisor_hc"] == fs]
    st.dataframe(v[list(COLS_VISTA)].rename(columns=COLS_VISTA), width="stretch", hide_index=True)
    st.caption(f"Mostrando {len(v)} de {len(df)} empleados")
    sep()
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("#### Empleados por supervisor")
        pr = df.groupby("supervisor_hc").size().reset_index(name="Empleados")
        pr["supervisor_hc"] = pr["supervisor_hc"].replace("", "Sin asignar")
        fig = charts.lollipop(pr, "supervisor_hc", "Empleados", "Empleados", alto=280, sufijo="",
                              color_fn=lambda _: "#3B82F6")
        if fig:
            st.plotly_chart(fig, width="stretch")
    with g2:
        st.markdown("#### Empleados por contratista")
        pc = df.groupby("contratista").size().reset_index(name="Empleados")
        fig2 = charts.treemap(pc, "contratista", "Empleados", alto=280)
        if fig2:
            st.plotly_chart(fig2, width="stretch")


def _tab_buscar() -> None:
    es_admin = state.usuario().es_admin
    q = st.text_input("Busca por nombre, DUI, ruta, contratista o supervisor",
                      placeholder="Ej: Juan Pérez / 061234567 / DS0012", key="emp_q")
    if not q or len(q.strip()) < 2:
        st.caption("Ingresa al menos 2 caracteres.")
        return
    with session_scope() as s:
        res = empleados.buscar(s, q)
    if res.empty:
        st.info("Sin resultados.")
        return
    st.caption(f"{len(res)} empleados encontrados" + ("" if es_admin else " · Solo lectura"))
    for emp in res.to_dict("records"):
        with st.expander(f"**{emp['nombre']}** — DUI {emp['dui']} — {emp['ruta']}"):
            if not es_admin:
                st.json({COLS_VISTA[k]: emp[k] for k in COLS_VISTA}, expanded=True)
                continue
            with st.form(f"edit_{emp['id']}"):
                c1, c2 = st.columns(2)
                vals = {}
                for i, (k, etiqueta) in enumerate(COLS_VISTA.items()):
                    vals[k] = (c1 if i % 2 == 0 else c2).text_input(etiqueta, value=emp.get(k) or "", key=f"e_{k}_{emp['id']}")
                b1, b2 = st.columns([3, 1])
                guardar = b1.form_submit_button("💾 Guardar cambios", type="primary", width="stretch")
                desactivar = b2.form_submit_button("🗑️ Desactivar", width="stretch")
            if guardar or desactivar:
                try:
                    with session_scope() as s:
                        if guardar:
                            empleados.editar(s, emp["id"], state.usuario().id, **vals)
                        else:
                            empleados.set_activo(s, emp["id"], False, state.usuario().id)
                except ValueError as e:
                    st.error(str(e))
                else:
                    state.invalidar()
                    state.flash("Empleado actualizado." if guardar else "Empleado desactivado.", "success")
                    st.rerun()


def _tab_inactivos() -> None:
    with session_scope() as s:
        df = empleados.listar(s, activos=False)
    if df.empty:
        st.info("No hay empleados inactivos.")
        return
    st.caption(f"{len(df)} empleados inactivos. Su historial de asistencias se conserva.")
    for emp in df.to_dict("records"):
        c1, c2 = st.columns([5, 1])
        c1.write(f"**{emp['nombre']}** — DUI {emp['dui']} — {emp['ruta']}")
        if c2.button("Reactivar", key=f"react_{emp['id']}"):
            with session_scope() as s:
                empleados.set_activo(s, emp["id"], True, state.usuario().id)
            state.invalidar()
            st.rerun()


def _tab_importar() -> None:
    st.info(
        "**Columnas reconocidas:** NOMBRE COMPLETO EMPLEADO · RUTA · CONTRATISTA · DUI · PUESTO · "
        "ESTATUS · TIPO DE RUTA · PIN · NOMBRE - SUPERVISOR\n\n"
        "Los empleados se actualizan **por DUI**: los existentes conservan su historial, los nuevos se "
        "agregan y los que ya no aparecen como ACTIVO se desactivan (no se borran)."
    )
    archivo = st.file_uploader("Archivo del HC (.xlsx)", type=["xlsx"], key="up_hc")
    if not archivo:
        return
    try:
        lectura = empleados.leer_hc(archivo)
    except Exception as e:  # archivo corrupto o formato no soportado
        st.error(f"No se pudo leer el archivo: {e}")
        return
    if lectura.columnas_faltantes:
        st.error("Faltan columnas obligatorias: " + ", ".join(lectura.columnas_faltantes))
        return
    desactivar = st.checkbox("Desactivar empleados que no aparecen en el archivo", value=True)
    with session_scope() as s:
        plan = empleados.planificar_importacion(s, lectura, desactivar_ausentes=desactivar)
        s.rollback()

    st.markdown("#### Vista previa de cambios")
    m = st.columns(5)
    m[0].metric("Nuevos", len(plan.nuevos))
    m[1].metric("Actualizados", len(plan.actualizados))
    m[2].metric("Reactivados", len(plan.reactivados))
    m[3].metric("Desactivados", len(plan.desactivados))
    m[4].metric("Omitidos", len(plan.omitidos))
    if plan.nuevos:
        with st.expander(f"Nuevos ({len(plan.nuevos)})"):
            st.dataframe(pd.DataFrame(plan.nuevos)[["nombre", "dui", "ruta", "contratista"]], hide_index=True)
    if plan.actualizados:
        with st.expander(f"Actualizados ({len(plan.actualizados)})"):
            st.dataframe(pd.DataFrame(
                [{"Empleado": n, "Cambios": ", ".join(f"{k}: {v}" for k, v in c.items())} for _, n, c in plan.actualizados]
            ), hide_index=True, width="stretch")
    if plan.desactivados:
        with st.expander(f"Se desactivarán ({len(plan.desactivados)})"):
            st.write(", ".join(n for _, n in plan.desactivados))
    if plan.omitidos:
        with st.expander(f"Filas omitidas ({len(plan.omitidos)})"):
            st.dataframe(pd.DataFrame(plan.omitidos), hide_index=True, width="stretch")

    hay_cambios = plan.nuevos or plan.actualizados or plan.reactivados or plan.desactivados
    if st.button("📥 Aplicar importación", type="primary", disabled=not hay_cambios):
        with session_scope() as s:
            plan = empleados.planificar_importacion(s, lectura, desactivar_ausentes=desactivar)
            empleados.aplicar_importacion(s, plan, state.usuario().id)
        state.invalidar()
        state.flash(f"✅ Importación aplicada: {plan.resumen()}", "success")
        st.rerun()
    if not hay_cambios:
        st.success("La base ya está al día con este archivo.")


def render() -> None:
    cabecera("👥", "Gestión de Empleados", "Visualiza, busca, edita e importa el personal")
    if state.usuario().es_admin:
        t1, t2, t3, t4 = st.tabs(["📋 Listado", "🔍 Buscar / Editar", "📥 Cargar HC", "💤 Inactivos"])
        with t3:
            _tab_importar()
        with t4:
            _tab_inactivos()
    else:
        t1, t2 = st.tabs(["📋 Listado", "🔍 Buscar"])
    with t1:
        _tab_listado()
    with t2:
        _tab_buscar()
