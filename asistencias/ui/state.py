"""Estado compartido de la interfaz: inicialización, usuario actual y caché."""

from __future__ import annotations

import logging
from datetime import date

import pandas as pd
import streamlit as st

from ..db import migrar, session_scope
from ..legado import importar_automatico
from ..services import ajustes, empleados, reportes
from ..services.auth import UsuarioActual, asegurar_admin_inicial, limpiar_sesiones_expiradas

log = logging.getLogger(__name__)
TTL = 120  # segundos de caché para datos de reportes


@st.cache_resource(show_spinner="Preparando base de datos…")
def inicializar() -> dict:
    """Se ejecuta una vez por proceso: migraciones + admin inicial."""
    migrar()
    with session_scope() as s:
        importar_automatico(s)
        asegurar_admin_inicial(s)
        limpiar_sesiones_expiradas(s)
    return {"version": 0}


def usuario() -> UsuarioActual:
    return st.session_state["usuario"]


def usuario_opcional() -> UsuarioActual | None:
    return st.session_state.get("usuario")


def requiere_admin() -> bool:
    if not usuario().es_admin:
        st.warning("🔒 Esta sección es solo para administradores.")
        return False
    return True


# ── Caché con invalidación ────────────────────────────────────────────────────
# Cada escritura llama a invalidar(); la versión forma parte de la clave de
# caché, así las lecturas posteriores ven datos frescos. El TTL acota la
# desactualización entre procesos/réplicas distintas.

def version() -> int:
    return inicializar()["version"]


def invalidar() -> None:
    inicializar()["version"] += 1


@st.cache_data(ttl=TTL, show_spinner=False)
def empleados_activos(v: int) -> pd.DataFrame:
    with session_scope() as s:
        return empleados.listar(s, activos=True)


@st.cache_data(ttl=TTL, show_spinner=False)
def datos_reporte(desde: date, hasta: date, v: int) -> dict:
    with session_scope() as s:
        emp, n_lab = reportes.por_empleado(s, desde, hasta)
        reg = reportes.registros(s, desde, hasta)
        return {
            "por_empleado": emp,
            "dias_laborables": n_lab,
            "registros": reg,
            "tendencia": reportes.tendencia(s, desde, hasta),
            "top_tardanzas": reportes.top_tardanzas(s, desde, hasta, 10),
        }


@st.cache_data(ttl=TTL, show_spinner=False)
def mapa_horarios(v: int) -> tuple[dict, str]:
    with session_scope() as s:
        return ajustes.mapa_horarios(s), ajustes.hora_limite_default(s)


def emp_activos() -> pd.DataFrame:
    return empleados_activos(version())


def reporte(desde: date, hasta: date) -> dict:
    return datos_reporte(desde, hasta, version())


def horarios() -> tuple[dict, str]:
    return mapa_horarios(version())


# ── Mensajes que sobreviven a st.rerun() ──────────────────────────────────────

def flash(mensaje: str, tipo: str = "toast") -> None:
    st.session_state.setdefault("_flash", []).append((tipo, mensaje))


def mostrar_flash() -> None:
    for tipo, msg in st.session_state.pop("_flash", []):
        {"toast": st.toast, "success": st.success, "warning": st.warning, "error": st.error}[tipo](msg)
