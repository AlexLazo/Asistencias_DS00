"""Registro de entrada: DUI, PIN, modo rápido, lista, justificaciones y correcciones."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ...db import session_scope
from ...models import MOTIVOS_JUSTIFICACION, Empleado
from ...services import asistencia, empleados
from ...timeutil import ahora, hoy
from .. import state
from ..components import ESTADO_ETIQUETA, aviso_vacio, cabecera, esc, inicial, sep, tarjeta_empleado


def _limite_para(emp) -> str:
    horarios, default = state.horarios()
    e = emp if isinstance(emp, Empleado) else Empleado(ruta=emp["ruta"], supervisor_hc=emp["supervisor_hc"])
    return asistencia.resolver_hora_limite(e, state.usuario().hora_limite, horarios, default)


def _notificar(res: asistencia.Resultado) -> None:
    if res.ok:
        state.flash(res.mensaje)
        state.invalidar()
    else:
        state.flash(res.mensaje, "warning")


def _filtros(df: pd.DataFrame, prefijo: str, con_supervisor: bool = True) -> pd.DataFrame:
    cols = st.columns(3 if con_supervisor else 2)
    rutas = ["Todas"] + sorted(x for x in df["ruta"].unique() if x)
    f_ruta = cols[0].selectbox("Ruta:", rutas, key=f"{prefijo}_ruta")
    conts = ["Todos"] + sorted(x for x in df["contratista"].unique() if x)
    f_cont = cols[1].selectbox("Contratista:", conts, key=f"{prefijo}_cont")
    f_sv = "Todos"
    if con_supervisor:
        svs = ["Todos"] + sorted(df["supervisor_hc"].replace("", "Sin asignar").unique())
        f_sv = cols[2].selectbox("Supervisor:", svs, key=f"{prefijo}_sv")
    out = df
    if f_ruta != "Todas":
        out = out[out["ruta"] == f_ruta]
    if f_cont != "Todos":
        out = out[out["contratista"] == f_cont]
    if f_sv != "Todos":
        out = out[out["supervisor_hc"].replace("", "Sin asignar") == f_sv]
    return out


# ── Búsqueda individual (DUI / PIN) ───────────────────────────────────────────

def _tab_busqueda(modo: str, ya_reg: set[int]) -> None:
    clave = f"_emp_{modo}"
    etiqueta = "DUI (9 dígitos)" if modo == "dui" else "PIN"
    with st.form(f"form_buscar_{modo}", clear_on_submit=True):
        ci, cb = st.columns([4, 1])
        valor = ci.text_input(etiqueta, label_visibility="collapsed",
                              placeholder="Ej: 061859412" if modo == "dui" else "PIN asignado")
        buscar = cb.form_submit_button("Buscar", type="primary", width="stretch")
    if buscar and valor:
        with session_scope() as s:
            if modo == "dui":
                e = empleados.por_dui(s, valor)
                encontrados = [e] if e else []
            else:
                encontrados = empleados.por_pin(s, valor)
        if not encontrados:
            st.session_state.pop(clave, None)
            st.error(f"No se encontró ningún empleado activo con ese {etiqueta.split()[0]}.")
            return
        if len(encontrados) > 1:
            st.warning(f"Hay {len(encontrados)} empleados con ese PIN. Usa la búsqueda por DUI y "
                       "corrige los PIN duplicados en Empleados.")
            st.session_state.pop(clave, None)
            return
        st.session_state[clave] = encontrados[0].id

    emp_id = st.session_state.get(clave)
    if not emp_id:
        return
    with session_scope() as s:
        emp = s.get(Empleado, emp_id)
    if emp is None:
        st.session_state.pop(clave, None)
        return
    ya = emp.id in ya_reg
    tarjeta_empleado(emp, ya, _limite_para(emp))
    if ya:
        return
    col_op, col_reg = st.columns([2, 1])
    with col_op:
        usar_actual = st.checkbox("Usar hora actual", value=True, key=f"{modo}_ahora")
        hora_manual = None
        if not usar_actual:
            hora_manual = st.time_input("Hora:", key=f"{modo}_hora", value=ahora().time().replace(microsecond=0))
            st.caption("⚠️ Las horas ingresadas manualmente quedan registradas en la auditoría.")
    with col_reg:
        sep(18)
        if st.button("✅ Registrar", type="primary", width="stretch", key=f"{modo}_reg"):
            with session_scope() as s:
                res = asistencia.registrar_entrada(s, emp.id, state.usuario(), hora_manual)
            _notificar(res)
            st.session_state.pop(clave, None)
            st.rerun()


# ── Modo rápido (kiosco) ──────────────────────────────────────────────────────

def _tab_rapido(df_emp: pd.DataFrame, ya_reg: set[int]) -> None:
    df_f = _filtros(df_emp, "rp")
    pendientes = df_f[~df_f["id"].isin(ya_reg)].reset_index(drop=True)
    total = len(df_f)
    hechos = total - len(pendientes)
    pct = round(hechos / total * 100) if total else 0
    col = "#10B981" if pct >= 85 else "#F59E0B" if pct >= 50 else "#3B82F6"
    st.markdown(
        f'<div style="background:#1E293B;border-radius:12px;padding:14px 20px;border:1px solid #334155;margin:12px 0 20px;">'
        f'<div style="display:flex;justify-content:space-between;margin-bottom:8px;">'
        f'<span style="color:#94A3B8;font-size:.85rem;">Progreso del grupo filtrado</span>'
        f'<span style="color:{col};font-weight:800;">{pct}% · {hechos}/{total}</span></div>'
        f'<div style="background:#0F172A;border-radius:6px;height:8px;overflow:hidden;">'
        f'<div style="background:{col};width:{pct}%;height:100%;border-radius:6px;"></div></div></div>',
        unsafe_allow_html=True,
    )
    if pendientes.empty:
        aviso_vacio("🎉", "¡Todos registrados!", "No quedan empleados pendientes con estos filtros.")
        return

    clave = "rp_idx_" + "_".join(str(st.session_state.get(f"rp_{k}")) for k in ("ruta", "cont", "sv"))
    idx = st.session_state.get(clave, 0) % len(pendientes)
    emp = pendientes.iloc[idx]
    chips = "".join(
        f'<span style="background:#0F172A;color:#94A3B8;padding:6px 14px;border-radius:20px;'
        f'font-size:.8rem;border:1px solid #334155;">{ic} {esc(emp[c])}</span>'
        for ic, c in (("🚌", "ruta"), ("🏢", "contratista"), ("💼", "posicion"), ("👤", "supervisor_hc"))
    )
    st.markdown(
        f'<div style="background:linear-gradient(135deg,#1E293B,#162032);border:1px solid #334155;'
        f'border-radius:24px;padding:32px 36px;max-width:680px;margin:0 auto;box-shadow:0 8px 32px rgba(0,0,0,.4);">'
        f'<div style="text-align:center;color:#64748B;font-size:.8rem;font-weight:700;text-transform:uppercase;'
        f'letter-spacing:1px;margin-bottom:22px;">Empleado {idx + 1} de {len(pendientes)} pendientes · '
        f'límite {esc(_limite_para(emp))}</div>'
        f'<div style="display:flex;align-items:center;gap:20px;margin-bottom:22px;">'
        f'<div style="width:72px;height:72px;flex-shrink:0;background:linear-gradient(135deg,#3B82F6,#1D4ED8);'
        f'border-radius:20px;display:flex;align-items:center;justify-content:center;font-size:2rem;'
        f'font-weight:900;color:#fff;">{inicial(emp["nombre"])}</div>'
        f'<div><div style="font-size:1.3rem;font-weight:800;color:#F1F5F9;line-height:1.2;">{esc(emp["nombre"])}</div>'
        f'<div style="color:#64748B;font-size:.85rem;margin-top:4px;">DUI: {esc(emp["dui"])}</div></div></div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:10px;">{chips}</div></div>',
        unsafe_allow_html=True,
    )
    sep()
    b1, b2, b3 = st.columns([1, 2, 1])
    if b1.button("⏮ Anterior", width="stretch", key="rp_prev"):
        st.session_state[clave] = (idx - 1) % len(pendientes)
        st.rerun()
    if b2.button("✅  Registrar entrada", type="primary", width="stretch", key="rp_reg"):
        with session_scope() as s:
            res = asistencia.registrar_entrada(s, int(emp["id"]), state.usuario())
        _notificar(res)
        st.rerun()  # el índice no avanza: el siguiente pendiente ocupa este lugar
    if b3.button("Saltar ⏭", width="stretch", key="rp_next"):
        st.session_state[clave] = (idx + 1) % len(pendientes)
        st.rerun()

    siguientes = pendientes.iloc[idx + 1: idx + 4]
    if not siguientes.empty:
        sep()
        st.caption("PRÓXIMOS")
        for _, r in siguientes.iterrows():
            st.markdown(
                f'<div style="background:#1E293B;border-radius:10px;padding:10px 14px;margin-bottom:4px;'
                f'border:1px solid #273548;display:flex;align-items:center;gap:10px;">'
                f'<div style="color:#CBD5E1;font-size:.85rem;font-weight:500;">{esc(r["nombre"])}</div>'
                f'<div style="color:#64748B;font-size:.78rem;margin-left:auto;">{esc(r["ruta"])}</div></div>',
                unsafe_allow_html=True,
            )


# ── Lista completa (selección múltiple) ──────────────────────────────────────

def _tab_lista(df_emp: pd.DataFrame, ya_reg: set[int]) -> None:
    df_f = _filtros(df_emp, "lista")
    c1, c2 = st.columns([3, 1])
    texto = c1.text_input("Buscar nombre o DUI", key="lista_txt", placeholder="Filtra la tabla…")
    solo_pend = c2.toggle("Solo pendientes", value=True, key="lista_solo")
    if texto:
        t = texto.strip().lower()
        df_f = df_f[df_f["nombre"].str.lower().str.contains(t, regex=False) | df_f["dui"].str.contains(t, regex=False)]
    pend = df_f[~df_f["id"].isin(ya_reg)]
    vista = pend if solo_pend else df_f

    st.caption(f"**{len(vista)}** mostrados · **{len(pend)}** pendientes · **{len(ya_reg)}** registrados hoy")
    if vista.empty:
        aviso_vacio("🎉", "Sin pendientes con estos filtros")
        return

    tabla = vista[["id", "nombre", "ruta", "contratista", "supervisor_hc", "dui"]].copy()
    tabla.insert(0, "Registrar", False)
    tabla["Estado"] = tabla["id"].map(lambda i: "✅ Registrado" if i in ya_reg else "⏳ Pendiente")
    editada = st.data_editor(
        tabla,
        key=f"lista_editor_{state.version()}",
        hide_index=True,
        width="stretch",
        height=min(560, 40 + 35 * len(tabla)),
        disabled=["id", "nombre", "ruta", "contratista", "supervisor_hc", "dui", "Estado"],
        column_config={
            "Registrar": st.column_config.CheckboxColumn("✔", width="small"),
            "id": None,
            "nombre": "Nombre", "ruta": "Ruta", "contratista": "Contratista",
            "supervisor_hc": "Supervisor", "dui": "DUI",
        },
    )
    seleccion = [int(i) for i in editada.loc[editada["Registrar"], "id"] if i not in ya_reg]
    a1, a2 = st.columns(2)
    if a1.button(f"✅ Registrar seleccionados ({len(seleccion)})", type="primary", width="stretch",
                 disabled=not seleccion, key="reg_sel"):
        _lote(seleccion)
    if a2.button(f"⚡ Registrar todos los pendientes filtrados ({len(pend)})", width="stretch",
                 disabled=pend.empty, key="reg_todos"):
        st.session_state["_confirmar_lote"] = [int(i) for i in pend["id"]]
    if ids := st.session_state.get("_confirmar_lote"):
        st.warning(f"¿Registrar la entrada de **{len(ids)}** empleados con la hora actual?")
        k1, k2 = st.columns(2)
        if k1.button("Sí, registrar", type="primary", key="conf_lote"):
            st.session_state.pop("_confirmar_lote")
            _lote(ids)
        if k2.button("Cancelar", key="cancel_lote"):
            st.session_state.pop("_confirmar_lote")
            st.rerun()


def _lote(ids: list[int]) -> None:
    with session_scope() as s:
        ok, omit = asistencia.registrar_lote(s, ids, state.usuario())
    state.invalidar()
    state.flash(f"✅ {ok} empleados registrados" + (f" · {omit} ya tenían registro" if omit else ""), "success")
    st.rerun()


# ── Justificaciones y correcciones ────────────────────────────────────────────

def _tab_justificar(df_emp: pd.DataFrame) -> None:
    st.markdown("#### 🩺 Justificar ausencia")
    st.caption("Incapacidades, vacaciones o permisos. Solo se marcan los días laborables sin entrada registrada.")
    opciones = {f"{r.nombre} · {r.dui} · {r.ruta}": int(r.id) for r in df_emp.itertuples()}
    with st.form("form_justificar", clear_on_submit=True):
        sel = st.selectbox("Empleado", list(opciones), index=None, placeholder="Escribe para buscar…")
        c1, c2, c3 = st.columns(3)
        desde = c1.date_input("Desde", value=hoy(), format="DD/MM/YYYY")
        hasta = c2.date_input("Hasta", value=hoy(), format="DD/MM/YYYY")
        motivo = c3.selectbox("Motivo", MOTIVOS_JUSTIFICACION, format_func=str.capitalize)
        obs = st.text_input("Observaciones (opcional)")
        enviar = st.form_submit_button("Guardar justificación", type="primary")
    if enviar:
        if not sel:
            st.error("Selecciona un empleado.")
            return
        try:
            with session_scope() as s:
                hechos, omit = asistencia.justificar(s, opciones[sel], desde, hasta, motivo, obs, state.usuario())
        except ValueError as e:
            st.error(str(e))
            return
        state.invalidar()
        st.success(f"{hechos} día(s) justificados." + (f" {omit} día(s) ya tenían entrada registrada." if omit else ""))

    sep(12)
    st.markdown("#### ↩️ Anular un registro de hoy")
    u = state.usuario()
    st.caption("Todo registro anulado queda en la auditoría." +
               ("" if u.es_admin else " Solo puedes anular registros que tú hiciste hoy."))
    with session_scope() as s:
        df = asistencia.registros_del_dia(s, hoy())
    if not u.es_admin:
        df = df[df["registrado_por"] == u.id]
    if df.empty:
        st.info("No hay registros que puedas anular hoy.")
        return
    etiquetas = {
        f"{r.nombre} · {r.hora_entrada.strftime('%H:%M') if r.hora_entrada else '—'} · "
        f"{ESTADO_ETIQUETA.get(r.estado, r.estado)}": int(r.asistencia_id)
        for r in df.itertuples()
    }
    with st.form("form_anular", clear_on_submit=True):
        sel = st.selectbox("Registro", list(etiquetas), index=None, placeholder="Selecciona…")
        motivo = st.text_input("Motivo de la anulación")
        anular = st.form_submit_button("Anular registro")
    if anular:
        if not sel:
            st.error("Selecciona un registro.")
            return
        try:
            with session_scope() as s:
                asistencia.anular_registro(s, etiquetas[sel], u, motivo)
        except (ValueError, PermissionError) as e:
            st.error(str(e))
            return
        state.invalidar()
        state.flash("Registro anulado.", "success")
        st.rerun()


# ── Página ────────────────────────────────────────────────────────────────────

def render() -> None:
    u = state.usuario()
    dia = hoy()
    cabecera("📋", "Registro de Entrada",
             f"Supervisor: {u.nombre}  ·  {dia.strftime('%d/%m/%Y')}  ·  {ahora().strftime('%H:%M')}")

    df_emp = state.emp_activos()
    if df_emp.empty:
        st.warning("No hay empleados cargados. Un administrador debe importar el HC en Empleados → Cargar Excel.")
        return
    with session_scope() as s:
        ya_reg = asistencia.ids_con_registro(s, dia)
    ya_reg &= set(df_emp["id"])
    pend = len(df_emp) - len(ya_reg)

    c1, c2, c3 = st.columns(3)
    c1.metric("Registrados hoy", len(ya_reg))
    c2.metric("Pendientes", pend)
    c3.metric("Tu hora límite base", u.hora_limite,
              help="Se usa solo si la ruta o el supervisor del empleado no tienen una regla propia.")
    sep()

    t_dui, t_pin, t_rapido, t_lista, t_just = st.tabs(
        ["🔍  DUI", "🔢  PIN", "⚡  Modo Rápido", "📋  Lista completa", "🩺  Justificar / Corregir"]
    )
    with t_dui:
        _tab_busqueda("dui", ya_reg)
    with t_pin:
        _tab_busqueda("pin", ya_reg)
    with t_rapido:
        _tab_rapido(df_emp, ya_reg)
    with t_lista:
        _tab_lista(df_emp, ya_reg)
    with t_just:
        _tab_justificar(df_emp)
