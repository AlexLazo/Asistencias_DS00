"""
app.py · Sistema de Control de Asistencias v5
Ejecutar: streamlit run app.py

Punto de entrada delgado: configura la página, autentica y enruta. La lógica
de negocio vive en `asistencias/services`, la interfaz en `asistencias/ui`.
"""

import streamlit as st

from asistencias.timeutil import ahora
from asistencias.ui import state
from asistencias.ui.auth import cerrar_sesion, pagina_cambio_obligatorio, pagina_login, restaurar_sesion
from asistencias.ui.components import esc, inicial, sep
from asistencias.ui.pages import configuracion, dashboard, empleados, registro, reportes
from asistencias.ui.theme import aplicar_css

st.set_page_config(
    page_title="Control de Asistencias",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="auto",
)
aplicar_css()

PAGINAS = {
    "dashboard": ("🏠  Dashboard", dashboard.render),
    "registro": ("📋  Registro de Entrada", registro.render),
    "reportes": ("📊  Reportes", reportes.render),
    "empleados": ("👥  Empleados", empleados.render),
    "config": ("⚙️  Configuración", configuracion.render),
}


def sidebar() -> str:
    u = state.usuario()
    pagina = st.session_state.get("pagina", "dashboard")
    with st.sidebar:
        rol = "Administrador" if u.es_admin else "Supervisor"
        st.markdown(
            f'<div style="background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);'
            f'border-radius:14px;padding:14px 16px;margin-bottom:20px;display:flex;align-items:center;gap:12px;">'
            f'<div style="width:42px;height:42px;flex-shrink:0;background:linear-gradient(135deg,#2563EB,#1D4ED8);'
            f'border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:1.1rem;'
            f'font-weight:800;color:#fff !important;">{inicial(u.nombre)}</div><div>'
            f'<div style="font-weight:700;font-size:.92rem;color:#fff !important;">{esc(u.nombre)}</div>'
            f'<div style="font-size:.74rem;color:rgba(255,255,255,.45) !important;margin-top:2px;">'
            f'@{esc(u.usuario)} · {rol}</div></div></div>',
            unsafe_allow_html=True,
        )
        for key, (label, _) in PAGINAS.items():
            tipo = "primary" if pagina == key else "secondary"
            if st.button(label, key=f"nav_{key}", type=tipo, width="stretch"):
                st.session_state["pagina"] = key
                st.rerun()
        st.markdown("<hr style='border-color:rgba(255,255,255,.1);margin:14px 0;'>", unsafe_allow_html=True)
        n = ahora()
        st.markdown(
            f'<div style="background:rgba(255,255,255,.04);border-radius:10px;padding:10px 14px;'
            f'text-align:center;color:rgba(255,255,255,.4) !important;font-size:.74rem;line-height:2.1;">'
            f'📅 {n:%d/%m/%Y}  ·  🕐 {n:%H:%M}</div>',
            unsafe_allow_html=True,
        )
        sep()
        if st.button("🚪  Cerrar sesión", key="logout", width="stretch"):
            cerrar_sesion()
            st.rerun()
    return pagina if pagina in PAGINAS else "dashboard"


def main() -> None:
    state.inicializar()
    if not restaurar_sesion():
        pagina_login()
        return
    u = state.usuario()
    if u.debe_cambiar_password:
        pagina_cambio_obligatorio(u.id)
        return
    pagina = sidebar()
    state.mostrar_flash()
    PAGINAS[pagina][1]()


main()
