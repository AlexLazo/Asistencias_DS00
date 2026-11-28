"""Tema visual: CSS global y estilo base de las gráficas Plotly."""

from __future__ import annotations

import streamlit as st

COLORES = {"presente": "#10B981", "tardanza": "#F59E0B", "ausente": "#EF4444", "justificado": "#8B5CF6"}
GRID = dict(gridcolor="#334155", linecolor="#334155", zerolinecolor="#334155")
LAYOUT = dict(
    plot_bgcolor="#1E293B",
    paper_bgcolor="#1E293B",
    font=dict(family="Segoe UI, system-ui, sans-serif", size=12, color="#CBD5E1"),
    margin=dict(t=36, b=20, l=8, r=8),
    legend=dict(orientation="h", y=-0.22, x=0.5, xanchor="center",
                bgcolor="rgba(0,0,0,0)", font=dict(size=11, color="#CBD5E1")),
)


def estilo_fig(fig, alto: int = 320, **kw):
    """Aplica el tema oscuro a una figura Plotly."""
    for ax in ("xaxis", "yaxis", "xaxis2", "yaxis2"):
        kw[ax] = {**GRID, **kw.get(ax, {})}
    fig.update_layout(height=alto, **LAYOUT, **kw)
    return fig


def color_pct(pct: float, alto: float = 85, medio: float = 60) -> str:
    return COLORES["presente"] if pct >= alto else COLORES["tardanza"] if pct >= medio else COLORES["ausente"]


def aplicar_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


CSS = """
<style>
/* ── Variables del tema oscuro ── */
:root {
    --bg      : #0F172A;
    --bg2     : #1E293B;
    --bg3     : #273548;
    --border  : #334155;
    --text    : #F1F5F9;
    --text2   : #94A3B8;
    --accent  : #3B82F6;
    --accent2 : #2563EB;
    --success : #10B981;
    --warning : #F59E0B;
    --danger  : #EF4444;
}

#MainMenu, footer, header { visibility: hidden; }

/* ── Fondo general ── */
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main {
    background: var(--bg) !important;
}
.main .block-container {
    padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1380px;
    background: var(--bg) !important;
}

/* ── Texto base ── */
.main, .main p, .main span, .main div, .main label,
.main h1, .main h2, .main h3, .main h4, .main h5 {
    color: var(--text) !important;
}
.main .stMarkdown p  { color: var(--text)  !important; }
.main small, .main caption { color: var(--text2) !important; }

/* ── Metricas ── */
[data-testid="metric-container"] {
    background: var(--bg2) !important; border-radius: 14px !important;
    padding: 22px 24px !important; border: 1px solid var(--border) !important;
    box-shadow: 0 4px 16px rgba(0,0,0,.3) !important;
}
[data-testid="stMetricValue"] { font-size: 2rem !important; font-weight: 800 !important; color: var(--text) !important; }
[data-testid="stMetricLabel"] { font-size: .72rem !important; font-weight: 700 !important; color: var(--text2) !important; text-transform: uppercase !important; letter-spacing: .7px !important; }
[data-testid="stMetricDelta"] { font-size: .82rem !important; }

/* ── Botones primarios ── */
button[kind="primary"],
button[kind="primaryFormSubmit"],
[data-testid="stFormSubmitButton"] > button,
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important;
    color: #fff !important; border: none !important;
    border-radius: 10px !important; font-weight: 700 !important;
    box-shadow: 0 3px 12px rgba(59,130,246,.4) !important;
    transition: all .18s !important;
}
button[kind="primary"]:hover,
button[kind="primaryFormSubmit"]:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    box-shadow: 0 6px 20px rgba(59,130,246,.55) !important;
    transform: translateY(-1px) !important;
}

/* ── Botones secundarios ── */
.main .stButton > button:not([kind="primary"]) {
    background: var(--bg3) !important; color: var(--text) !important;
    border: 1px solid var(--border) !important; border-radius: 10px !important;
    font-weight: 600 !important; transition: all .15s !important;
}
.main .stButton > button:not([kind="primary"]):hover {
    background: var(--bg2) !important; border-color: var(--accent) !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: var(--bg2) !important; border-radius: 12px !important;
    padding: 4px !important; gap: 3px !important;
    border: 1px solid var(--border) !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 9px !important; padding: 9px 20px !important;
    font-weight: 600 !important; color: var(--text2) !important;
    background: transparent !important; border: none !important;
}
.stTabs [aria-selected="true"] {
    background: var(--bg3) !important; color: var(--text) !important;
    box-shadow: 0 2px 8px rgba(0,0,0,.3) !important;
}

/* ── Forms ── */
[data-testid="stForm"] {
    background: var(--bg2) !important; border-radius: 14px !important;
    border: 1px solid var(--border) !important; padding: 22px !important;
    box-shadow: 0 4px 16px rgba(0,0,0,.25) !important;
}

/* ── Inputs ── */
[data-testid="stTextInput"] > div > div,
[data-testid="stSelectbox"] > div > div,
[data-testid="stDateInput"] > div > div,
[data-testid="stTimeInput"] > div > div {
    border-radius: 10px !important;
    background: var(--bg3) !important;
    border-color: var(--border) !important;
}
[data-testid="stTextInput"] input,
[data-testid="stSelectbox"] input,
[data-testid="stDateInput"] input {
    color: var(--text) !important;
    background: transparent !important;
}
[data-testid="stTextInput"] input::placeholder { color: var(--text2) !important; }
[data-testid="stTextInput"] > div > div:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(59,130,246,.2) !important;
}

/* ── Labels de inputs ── */
[data-testid="stTextInput"] label,
[data-testid="stSelectbox"] label,
[data-testid="stDateInput"] label,
[data-testid="stCheckbox"] label,
[data-testid="stTimeInput"] label,
[data-testid="stRadio"] label {
    color: var(--text2) !important; font-weight: 600 !important; font-size: .875rem !important;
}

/* ── Expanders ── */
[data-testid="stExpander"] {
    border-radius: 12px !important; border: 1px solid var(--border) !important;
    background: var(--bg2) !important;
}
[data-testid="stExpander"] summary p { color: var(--text) !important; font-weight: 600 !important; }

/* ── Dataframes ── */
[data-testid="stDataFrame"] {
    border-radius: 12px !important; border: 1px solid var(--border) !important;
    box-shadow: 0 4px 16px rgba(0,0,0,.25) !important;
}

/* ── Caption ── */
[data-testid="stCaptionContainer"] p { color: var(--text2) !important; font-size: .8rem !important; }

/* ── Alertas ── */
div[data-testid="stAlert"] {
    border-radius: 12px !important; border-width: 1px !important;
}
div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span { color: var(--text) !important; font-weight: 500 !important; }

/* ── Checkbox ── */
[data-testid="stCheckbox"] label { color: var(--text) !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }

/* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   SIDEBAR — fondo ligeramente mas oscuro que el main, sin cambios bruscos
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */
section[data-testid="stSidebar"] {
    background: #070E1A !important;
    border-right: 1px solid rgba(255,255,255,.06) !important;
}
section[data-testid="stSidebar"] * { color: rgba(255,255,255,.78) !important; }
section[data-testid="stSidebar"] .stButton > button,
section[data-testid="stSidebar"] .stButton > button:not([kind="primary"]) {
    background: rgba(255,255,255,.05) !important;
    color: rgba(255,255,255,.78) !important;
    border: 1px solid transparent !important;
    border-radius: 10px !important; padding: 10px 16px !important;
    text-align: left !important; font-size: .875rem !important;
    font-weight: 500 !important; box-shadow: none !important;
    width: 100% !important; margin-bottom: 2px !important;
    transform: none !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: rgba(59,130,246,.22) !important;
    border: 1px solid rgba(59,130,246,.55) !important;
    color: #fff !important; font-weight: 700 !important;
}
section[data-testid="stSidebar"] .stButton > button p { text-align: left !important; width: 100%; }
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,.12) !important; color: #fff !important;
    border-color: rgba(255,255,255,.15) !important; transform: translateX(3px) !important;
}
/* ── Responsive: tarjetas y tablas en pantallas pequeñas ── */
@media (max-width: 640px) {
    .main .block-container { padding-left: .8rem; padding-right: .8rem; }
    [data-testid="stMetricValue"] { font-size: 1.5rem !important; }
}
</style>
"""
