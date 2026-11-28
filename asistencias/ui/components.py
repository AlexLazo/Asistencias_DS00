"""
Componentes visuales reutilizables.

Todo texto que viene de la base (nombres, rutas...) pasa por `esc()` antes de
insertarse en HTML, para evitar inyección de código desde el Excel del HC.
"""

from __future__ import annotations

import html

import streamlit as st

from .theme import color_pct


def esc(v) -> str:
    if v is None:
        return "—"
    s = str(v).strip()
    return html.escape(s) if s else "—"


def sep(alto: int = 6) -> None:
    st.markdown(f"<div style='height:{alto}px'></div>", unsafe_allow_html=True)


def inicial(nombre) -> str:
    n = str(nombre or "").strip()
    return html.escape(n[0].upper()) if n else "?"


def cabecera(icono: str, titulo: str, sub: str = "") -> None:
    sub_h = (
        f'<p style="margin:4px 0 0;font-size:.84rem;opacity:.75;color:#CBD5E1;">{esc(sub)}</p>'
        if sub else ""
    )
    st.markdown(
        f'<div style="background:linear-gradient(100deg,#0F2A5C,#1A4DBF);'
        f'padding:22px 28px;border-radius:16px;margin-bottom:26px;'
        f'display:flex;align-items:center;gap:18px;box-shadow:0 6px 28px rgba(26,77,191,.35);">'
        f'<span style="font-size:2.2rem;line-height:1;">{icono}</span>'
        f'<div><h2 style="margin:0;font-size:1.35rem;font-weight:800;color:#fff;">{esc(titulo)}</h2>{sub_h}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _campo(etiqueta: str, valor) -> str:
    return (
        f'<div><div style="font-size:.7rem;text-transform:uppercase;color:#64748B;font-weight:700;">{etiqueta}</div>'
        f'<div style="font-weight:600;color:#CBD5E1;font-size:.9rem;margin-top:2px;">{esc(valor)}</div></div>'
    )


def tarjeta_empleado(emp, ya_registrado: bool = False, hora_limite: str | None = None) -> None:
    """`emp` puede ser un modelo Empleado o un dict/Series con las mismas claves."""
    get = (lambda k: getattr(emp, k, None)) if hasattr(emp, "__table__") else (lambda k: emp.get(k))
    badge = (
        '<span style="background:#065F46;color:#6EE7B7;padding:5px 14px;border-radius:20px;'
        'font-size:.76rem;font-weight:700;">✅ Registrado</span>'
        if ya_registrado else
        '<span style="background:#78350F;color:#FCD34D;padding:5px 14px;border-radius:20px;'
        'font-size:.76rem;font-weight:700;">⏳ Pendiente</span>'
    )
    extra = _campo("Hora límite", hora_limite) if hora_limite else ""
    st.markdown(
        f'<div style="background:#1E293B;border-radius:16px;padding:22px 26px;border:1px solid #334155;'
        f'box-shadow:0 4px 16px rgba(0,0,0,.3);margin:14px 0;">'
        f'<div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap;">'
        f'<div style="width:56px;height:56px;flex-shrink:0;background:linear-gradient(135deg,#3B82F6,#1D4ED8);'
        f'border-radius:16px;display:flex;align-items:center;justify-content:center;font-size:1.5rem;'
        f'font-weight:900;color:#fff;">{inicial(get("nombre"))}</div>'
        f'<div style="flex:1;min-width:180px;">'
        f'<div style="font-weight:800;font-size:1.06rem;color:#F1F5F9;">{esc(get("nombre"))}</div>'
        f'<div style="color:#94A3B8;font-size:.82rem;margin-top:3px;">DUI {esc(get("dui"))} · {esc(get("posicion"))}</div>'
        f'</div>{badge}</div>'
        f'<div style="height:1px;background:#334155;margin:14px 0;"></div>'
        f'<div style="display:flex;gap:28px;flex-wrap:wrap;">'
        f'{_campo("Ruta", get("ruta"))}{_campo("Contratista", get("contratista"))}'
        f'{_campo("Supervisor", get("supervisor_hc"))}{_campo("Tipo Ruta", get("tipo_ruta"))}{extra}'
        f'</div></div>',
        unsafe_allow_html=True,
    )


def barra_progreso(titulo: str, detalle: str, pct: float, chips: list[tuple[str, str]] | None = None) -> None:
    col = color_pct(pct)
    chips_h = ""
    if chips:
        chips_h = '<div style="display:flex;gap:24px;margin-top:12px;flex-wrap:wrap;">' + "".join(
            f'<span style="font-size:.8rem;color:{c};font-weight:600;">{esc(t)}</span>' for t, c in chips
        ) + "</div>"
    st.markdown(
        f'<div style="background:#1E293B;border-radius:16px;padding:20px 26px;'
        f'border:1px solid #334155;box-shadow:0 4px 16px rgba(0,0,0,.25);margin-bottom:20px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:12px;">'
        f'<div><div style="font-weight:700;color:#F1F5F9;font-size:.95rem;">{esc(titulo)}</div>'
        f'<div style="color:#94A3B8;font-size:.82rem;margin-top:2px;">{esc(detalle)}</div></div>'
        f'<div style="font-size:1.9rem;font-weight:900;color:{col};">{pct:.0f}%</div></div>'
        f'<div style="background:#0F172A;border-radius:8px;height:12px;overflow:hidden;">'
        f'<div style="background:{col};height:100%;width:{min(pct, 100):.1f}%;border-radius:8px;'
        f'box-shadow:0 0 10px {col}88;"></div></div>{chips_h}</div>',
        unsafe_allow_html=True,
    )


def aviso_vacio(icono: str, titulo: str, texto: str = "", color: str = "#10B981") -> None:
    st.markdown(
        f'<div style="background:#1E293B;border-radius:20px;padding:40px 30px;'
        f'text-align:center;border:1px solid #334155;margin-top:10px;">'
        f'<div style="font-size:3rem;margin-bottom:12px;">{icono}</div>'
        f'<div style="font-size:1.2rem;font-weight:800;color:{color};margin-bottom:6px;">{esc(titulo)}</div>'
        f'<div style="color:#64748B;font-size:.9rem;">{esc(texto) if texto else ""}</div></div>',
        unsafe_allow_html=True,
    )


ESTADO_ETIQUETA = {
    "presente": "✅ A tiempo",
    "tardanza": "⏰ Tardanza",
    "justificado": "🩺 Justificado",
}
