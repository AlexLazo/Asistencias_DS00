"""Configuración: cuenta, usuarios, horarios, calendario y sistema."""

from __future__ import annotations

import os
import tempfile
from datetime import timedelta

import streamlit as st
from sqlalchemy import func, select

from ... import legado
from ...db import session_scope
from ...models import DIM_RUTA, DIM_SUPERVISOR_HC, ROLES, Asistencia
from ...services import ajustes, auditoria, auth, reportes
from ...timeutil import hoy, validar_hora_hhmm
from .. import state
from ..auth import formulario_cambio_password, refrescar_usuario
from ..components import cabecera, sep

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _ok(msg: str) -> None:
    state.invalidar()
    state.flash(msg, "success")
    st.rerun()


# ── Mi cuenta ─────────────────────────────────────────────────────────────────

def _tab_cuenta() -> None:
    u = state.usuario()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Mi hora límite base")
        st.caption("Se usa solo cuando la ruta o el supervisor del empleado no tienen una regla en "
                   "Configuración → Horarios.")
        with st.form("form_mi_hora"):
            nh = st.text_input("Hora límite (HH:MM)", value=u.hora_limite)
            if st.form_submit_button("💾 Guardar", type="primary"):
                try:
                    with session_scope() as s:
                        auth.actualizar_usuario(s, u.id, u.id, hora_limite=nh)
                except ValueError as e:
                    st.error(str(e))
                else:
                    refrescar_usuario()
                    _ok(f"Hora límite actualizada a {validar_hora_hhmm(nh)}.")
    with c2:
        st.markdown("#### Cambiar contraseña")
        formulario_cambio_password(u.id, "form_pwd")


# ── Usuarios ──────────────────────────────────────────────────────────────────

def _tab_usuarios() -> None:
    yo = state.usuario()
    with session_scope() as s:
        df = auth.listar_usuarios(s)
    vista = df.drop(columns="id").copy()
    vista["activo"] = vista["activo"].map({True: "✅ Activo", False: "❌ Inactivo"})
    vista.columns = ["Usuario", "Nombre", "Rol", "Hora límite", "Estado", "Último ingreso (UTC)"]
    st.dataframe(vista, width="stretch", hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### ➕ Nuevo usuario")
        with st.form("form_nuevo_usuario", clear_on_submit=True):
            nu = st.text_input("Usuario")
            nn = st.text_input("Nombre completo")
            a, b = st.columns(2)
            rol = a.selectbox("Rol", ROLES, index=1)
            hl = b.text_input("Hora límite base", value="08:00")
            pw = st.text_input("Contraseña temporal", type="password",
                               help="El usuario deberá cambiarla en su primer ingreso.")
            if st.form_submit_button("Crear usuario", type="primary"):
                try:
                    with session_scope() as s:
                        auth.crear_usuario(s, nu, nn, pw, rol=rol, hora_limite=hl, creado_por=yo.id)
                except ValueError as e:
                    st.error(str(e))
                else:
                    _ok(f"Usuario '{nu}' creado.")
    with c2:
        st.markdown("#### ✏️ Editar usuario")
        if df.empty:
            return
        sel = st.selectbox("Usuario", df["usuario"].tolist(), key="edit_usr")
        r = df[df["usuario"] == sel].iloc[0]
        with st.form("form_edit_usuario"):
            nombre = st.text_input("Nombre", value=r["nombre"])
            a, b = st.columns(2)
            rol = a.selectbox("Rol", ROLES, index=ROLES.index(r["rol"]))
            hl = b.text_input("Hora límite base", value=r["hora_limite"])
            activo = st.checkbox("Activo", value=bool(r["activo"]))
            if st.form_submit_button("💾 Guardar", type="primary"):
                try:
                    with session_scope() as s:
                        auth.actualizar_usuario(s, int(r["id"]), yo.id, nombre=nombre, rol=rol,
                                                hora_limite=hl, activo=activo)
                except ValueError as e:
                    st.error(str(e))
                else:
                    if int(r["id"]) == yo.id:
                        refrescar_usuario()
                    _ok("Usuario actualizado.")
        if st.button("🔑 Restablecer contraseña", key="reset_pw", disabled=int(r["id"]) == yo.id,
                     help="Genera una contraseña temporal y cierra sus sesiones abiertas."):
            with session_scope() as s:
                temporal = auth.restablecer_password(s, int(r["id"]), yo.id)
            st.success(f"Contraseña temporal de **{sel}**: `{temporal}` — compártela por un canal seguro; "
                       "no se volverá a mostrar.")


# ── Horarios ──────────────────────────────────────────────────────────────────

def _tab_horarios() -> None:
    yo = state.usuario()
    st.markdown("#### Cómo se decide la hora límite")
    st.markdown("1. Regla de la **ruta** del empleado → 2. Regla del **supervisor del HC** → "
                "3. Hora base del **usuario que registra** → 4. **Valor por defecto**")
    with session_scope() as s:
        default = ajustes.hora_limite_default(s)
        reglas = ajustes.listar_horarios(s)
    emp = state.emp_activos()

    c1, c2 = st.columns([1, 2])
    with c1:
        with st.form("form_default"):
            nd = st.text_input("Hora límite por defecto", value=default)
            if st.form_submit_button("Guardar", type="primary"):
                try:
                    with session_scope() as s:
                        ajustes.set_parametro(s, "hora_limite_default", validar_hora_hhmm(nd), yo.id)
                except ValueError as e:
                    st.error(str(e))
                else:
                    _ok("Hora por defecto actualizada.")
    with c2:
        with st.form("form_regla", clear_on_submit=True):
            a, b, c = st.columns([1, 2, 1])
            dim = a.selectbox("Aplicar a", [DIM_SUPERVISOR_HC, DIM_RUTA],
                              format_func={DIM_RUTA: "Ruta", DIM_SUPERVISOR_HC: "Supervisor HC"}.get)
            opciones = sorted((set(emp["supervisor_hc"]) | set(emp["ruta"])) - {""}) if not emp.empty else []
            valor = b.selectbox("Valor", opciones, index=None, placeholder="Ruta o supervisor…",
                                accept_new_options=True)
            hora = c.text_input("Hora límite", value="07:00")
            if st.form_submit_button("➕ Guardar regla", type="primary"):
                try:
                    with session_scope() as s:
                        ajustes.guardar_horario(s, dim, valor or "", hora, yo.id)
                except ValueError as e:
                    st.error(str(e))
                else:
                    _ok("Regla guardada.")
    sep()
    if reglas.empty:
        st.info("No hay reglas. Ejemplo: Supervisor HC «JOSE ALEXANDER GARCIA» → 06:30.")
        return
    for r in reglas.itertuples():
        a, b, c, d = st.columns([1, 3, 1, 1])
        a.write("🚌 Ruta" if r.dimension == DIM_RUTA else "👤 Supervisor")
        b.write(f"**{r.valor}**")
        c.write(r.hora_limite)
        if d.button("Eliminar", key=f"del_regla_{r.id}"):
            with session_scope() as s:
                ajustes.eliminar_horario(s, r.id, yo.id)
            _ok("Regla eliminada.")


# ── Calendario ────────────────────────────────────────────────────────────────

def _tab_calendario() -> None:
    yo = state.usuario()
    with session_scope() as s:
        dias = ajustes.dias_laborables(s)
        feriados = ajustes.listar_feriados(s)
    st.markdown("#### Días laborables")
    st.caption("Las ausencias solo se cuentan en días laborables que no sean feriado.")
    sel = st.multiselect("Días", list(range(7)), default=dias, format_func=lambda d: ajustes.NOMBRES_DIA[d])
    if st.button("Guardar días", type="primary", disabled=sorted(sel) == dias):
        try:
            with session_scope() as s:
                ajustes.set_dias_laborables(s, sel, yo.id)
        except ValueError as e:
            st.error(str(e))
        else:
            _ok("Días laborables actualizados.")
    sep(12)
    st.markdown("#### Feriados y días no laborables")
    with st.form("form_feriado", clear_on_submit=True):
        a, b = st.columns([1, 3])
        f = a.date_input("Fecha", value=hoy(), format="DD/MM/YYYY")
        desc = b.text_input("Descripción", placeholder="Ej: Día del Trabajo")
        if st.form_submit_button("➕ Agregar", type="primary"):
            with session_scope() as s:
                ajustes.agregar_feriado(s, f, desc, yo.id)
            _ok("Feriado agregado.")
    for r in feriados.itertuples():
        a, b, c = st.columns([1, 3, 1])
        a.write(r.fecha.strftime("%d/%m/%Y"))
        b.write(r.descripcion or "—")
        if c.button("Eliminar", key=f"del_fer_{r.fecha}"):
            with session_scope() as s:
                ajustes.eliminar_feriado(s, r.fecha, yo.id)
            _ok("Feriado eliminado.")


# ── Sistema ───────────────────────────────────────────────────────────────────

def _tab_sistema() -> None:
    with session_scope() as s:
        total_reg = s.scalar(select(func.count()).select_from(Asistencia)) or 0
        d30 = s.scalar(select(func.count()).select_from(Asistencia)
                       .where(Asistencia.fecha >= hoy() - timedelta(days=30))) or 0
        n_usr = len(auth.listar_usuarios(s))
        log = auditoria.listar(s, 300)
    c = st.columns(4)
    c[0].metric("Empleados activos", len(state.emp_activos()))
    c[1].metric("Registros (30 días)", d30)
    c[2].metric("Registros (total)", total_reg)
    c[3].metric("Usuarios", n_usr)
    sep()

    def respaldo() -> bytes:
        with session_scope() as s:
            return reportes.exportar_excel(s, hoy() - timedelta(days=365), hoy())

    st.download_button("📦 Descargar respaldo Excel (último año)", data=respaldo, on_click="ignore",
                       file_name=f"respaldo_{hoy():%Y%m%d}.xlsx", mime=XLSX, type="primary")
    st.caption("Para un respaldo completo de la base usa los backups de PostgreSQL de Railway.")
    sep(12)
    _importar_version_anterior()
    sep(12)
    st.markdown("#### 🧾 Auditoría (últimos 300 eventos)")
    st.dataframe(log, width="stretch", hide_index=True, height=420)


def _importar_version_anterior() -> None:
    st.markdown("#### ⬆️ Importar datos de la versión anterior")
    st.caption(
        "Sube el **respaldo Excel** que genera la versión anterior (Configuración → Base de datos → "
        "Generar respaldo Excel) o su archivo **asistencias.db**. Empleados y asistencias se emparejan "
        "por DUI; lo que ya exista no se duplica, así que puedes repetir la importación sin riesgo."
    )
    archivo = st.file_uploader("Respaldo (.xlsx) o base (.db)", type=["xlsx", "db", "sqlite"], key="up_legado")
    if not archivo or not st.button("Importar", type="primary", key="btn_legado"):
        return
    try:
        with session_scope() as s:
            if archivo.name.lower().endswith(".xlsx"):
                res = legado.importar_respaldo_excel(s, archivo)
            else:
                with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
                    tmp.write(archivo.getbuffer())
                try:
                    res = legado.importar(s, tmp.name)
                finally:
                    os.unlink(tmp.name)
            auditoria.registrar(s, state.usuario().id, "importar_version_anterior", "sistema", None, archivo.name)
    except Exception as e:  # archivo inválido o de otro formato
        st.error(f"No se pudo importar: {e}")
        return
    _ok(f"✅ Importación completa — {res}")


def render() -> None:
    cabecera("⚙️", "Configuración", "Ajustes de cuenta y del sistema")
    if not state.usuario().es_admin:
        _tab_cuenta()
        return
    t1, t2, t3, t4, t5 = st.tabs(["👤 Mi cuenta", "👥 Usuarios", "🕐 Horarios", "📅 Calendario", "🗄️ Sistema"])
    with t1:
        _tab_cuenta()
    with t2:
        _tab_usuarios()
    with t3:
        _tab_horarios()
    with t4:
        _tab_calendario()
    with t5:
        _tab_sistema()
