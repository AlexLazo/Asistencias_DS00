"""
Inicio de sesión.

La sesión se guarda en el servidor (tabla `sesiones`). El navegador solo
conserva un token aleatorio en la URL (`?s=...`) para sobrevivir a recargas;
el token expira, se revoca al cerrar sesión o cambiar la contraseña, y queda
atado al navegador que lo creó.
"""

from __future__ import annotations

import time

import streamlit as st

from ..db import session_scope
from ..security import validar_password
from ..services import auth
from .components import sep

REVALIDAR_SEG = 300


def _user_agent() -> str | None:
    try:
        return st.context.headers.get("User-Agent")
    except Exception:
        return None


def _token() -> str:
    try:
        return st.query_params.get("s", "")
    except Exception:
        return ""


def restaurar_sesion() -> bool:
    """Valida el token de la URL. Re-consulta la base cada pocos minutos."""
    token = _token()
    if not token:
        st.session_state.pop("usuario", None)
        return False
    if (
        st.session_state.get("usuario")
        and st.session_state.get("_token") == token
        and time.time() - st.session_state.get("_validado", 0) < REVALIDAR_SEG
    ):
        return True
    with session_scope() as s:
        u = auth.validar_sesion(s, token, _user_agent())
    if u is None:
        st.session_state.pop("usuario", None)
        try:
            del st.query_params["s"]
        except KeyError:
            pass
        return False
    st.session_state.update(usuario=u, _token=token, _validado=time.time())
    return True


def refrescar_usuario() -> None:
    """Fuerza a releer el usuario (tras cambiar su hora límite o contraseña)."""
    st.session_state["_validado"] = 0


def cerrar_sesion() -> None:
    token = _token()
    if token:
        with session_scope() as s:
            auth.revocar_sesion(s, token)
    st.query_params.clear()
    for k in list(st.session_state.keys()):
        del st.session_state[k]


def pagina_login() -> None:
    _, col, _ = st.columns([1, 1.1, 1])
    with col:
        st.markdown(
            '<div style="text-align:center;padding:48px 0 24px;">'
            '<div style="width:80px;height:80px;margin:0 auto 20px;'
            'background:linear-gradient(135deg,#1E40AF,#2563EB);border-radius:22px;'
            'display:flex;align-items:center;justify-content:center;font-size:2.2rem;'
            'box-shadow:0 12px 32px rgba(37,99,235,.38);">📋</div>'
            '<h2 style="color:#F1F5F9;font-size:1.75rem;font-weight:900;margin:0 0 6px;">Control de Asistencias</h2>'
            '<p style="color:#94A3B8;font-size:.92rem;margin:0;">Sistema de Registro de Entrada Matinal</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        with st.form("login_form"):
            st.markdown("**Iniciar sesión**")
            usuario = st.text_input("Usuario", placeholder="Ingresa tu usuario")
            password = st.text_input("Contraseña", placeholder="••••••••", type="password")
            sep()
            enviar = st.form_submit_button("Ingresar al sistema", type="primary", width="stretch")

        if enviar:
            if not usuario or not password:
                st.warning("Ingresa usuario y contraseña.")
            else:
                with session_scope() as s:
                    u, error = auth.autenticar(s, usuario, password)
                    token = auth.crear_sesion(s, u.id, _user_agent()) if u else None
                if u is None:
                    st.error(error)
                else:
                    st.query_params["s"] = token
                    st.session_state.update(usuario=u, _token=token, _validado=time.time(), pagina="dashboard")
                    st.rerun()

        st.markdown(
            '<p style="text-align:center;color:#64748B;font-size:.76rem;margin-top:18px;">'
            '¿Problemas para acceder? Contacta al administrador.</p>',
            unsafe_allow_html=True,
        )


def formulario_cambio_password(usuario_id: int, key: str) -> bool:
    """Formulario de cambio de contraseña. Devuelve True si se cambió."""
    with st.form(key):
        actual = st.text_input("Contraseña actual", type="password")
        nueva = st.text_input("Nueva contraseña", type="password",
                              help="Mínimo 8 caracteres, combinando letras y números.")
        nueva2 = st.text_input("Confirmar nueva contraseña", type="password")
        sep()
        if not st.form_submit_button("🔑 Cambiar contraseña", type="primary", width="stretch"):
            return False
    if not all([actual, nueva, nueva2]):
        st.error("Completa todos los campos.")
        return False
    if nueva != nueva2:
        st.error("Las contraseñas no coinciden.")
        return False
    err = validar_password(nueva)
    if err:
        st.error(err)
        return False
    try:
        with session_scope() as s:
            auth.cambiar_password(s, usuario_id, actual, nueva, token_actual=_token())
    except ValueError as e:
        st.error(str(e))
        return False
    refrescar_usuario()
    st.success("Contraseña actualizada.")
    return True


def pagina_cambio_obligatorio(usuario_id: int) -> None:
    _, col, _ = st.columns([1, 1.2, 1])
    with col:
        st.markdown("### 🔐 Cambia tu contraseña")
        st.info("Por seguridad debes definir una contraseña nueva antes de continuar.")
        if formulario_cambio_password(usuario_id, "form_pwd_obligatorio"):
            time.sleep(0.8)
            st.rerun()
        if st.button("Cerrar sesión"):
            cerrar_sesion()
            st.rerun()
