"""
app.py  ·  Sistema de Control de Asistencias v4
Ejecutar: streamlit run app.py
"""
import os, time, tempfile
import streamlit.components.v1 as components
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import DB

# ── Zona horaria El Salvador (UTC-6) ──────────────────────────────────────────
_TZ = timezone(timedelta(hours=-6))

def _now() -> datetime:
    return datetime.now(_TZ)

def _today() -> date:
    return _now().date()

# ── Configuracion de pagina ────────────────────────────────────────────────────
st.set_page_config(
    page_title="Control de Asistencias",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS — Tema oscuro profesional ─────────────────────────────────────────────
st.markdown("""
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
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,.12) !important; color: #fff !important;
    border-color: rgba(255,255,255,.15) !important; transform: translateX(3px) !important;
}
</style>
""", unsafe_allow_html=True)


# ── Paleta de colores para graficas ───────────────────────────────────────────
_COL = {"presente": "#10B981", "tardanza": "#F59E0B", "ausente": "#EF4444"}
_GRID = dict(gridcolor="#334155", linecolor="#334155", zerolinecolor="#334155")
_LAY  = dict(
    plot_bgcolor="#1E293B", paper_bgcolor="#1E293B",
    font=dict(family="Segoe UI, system-ui, sans-serif", size=12, color="#CBD5E1"),
    margin=dict(t=36, b=20, l=8, r=8),
    legend=dict(orientation="h", y=-0.22, x=0.5, xanchor="center",
                bgcolor="rgba(0,0,0,0)", font=dict(size=11, color="#CBD5E1")),
)

def _fig(f, h=320, **kw):
    # Aplicar grid oscuro a los ejes que ya existan en el figure o en kw
    for ax in ("xaxis", "yaxis", "xaxis2", "yaxis2"):
        if ax in kw:
            kw[ax] = {**_GRID, **kw[ax]}
        else:
            kw[ax] = _GRID.copy()
    f.update_layout(height=h, **_LAY, **kw)
    return f



# ── Conexion DB ────────────────────────────────────────────────────────────────
def get_db() -> DB:
    if "db" not in st.session_state:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.getenv("DATABASE_PATH", os.path.join(script_dir, "asistencias.db"))
        st.session_state.db = DB(path)
    return st.session_state.db


# ── Persistencia de sesion via query params ────────────────────────────────────
def _restaurar_sesion(db: DB) -> bool:
    """Lee ?sv=ID de la URL y recarga los datos del supervisor desde la BD."""
    try:
        sv_id_str = st.query_params.get("sv", "")
        if not sv_id_str:
            return False
        sv_id = int(sv_id_str)
        df_sv = db.supervisores()
        row = df_sv[(df_sv["id"] == sv_id) & (df_sv["activo"] == 1)]
        if row.empty:
            return False
        r = row.iloc[0]
        st.session_state.update({
            "logged_in" : True,
            "sv_id"     : int(r["id"]),
            "sv_nombre" : r["nombre"],
            "sv_usuario": r["usuario"],
            "sv_limite" : r["hora_limite"],
        })
        if "pagina" not in st.session_state:
            st.session_state["pagina"] = "dashboard"
        return True
    except Exception:
        return False


def _guardar_sesion(sv_id: int):
    try:
        st.query_params["sv"] = str(sv_id)
    except Exception:
        pass


def _limpiar_sesion():
    try:
        st.query_params.clear()
    except Exception:
        pass


# ── Componentes de UI ──────────────────────────────────────────────────────────
def cabecera(icono, titulo, sub=""):
    sub_h = f'<p style="margin:4px 0 0;font-size:.84rem;opacity:.75;color:#CBD5E1;">{sub}</p>' if sub else ""
    st.markdown(
        f'<div style="background:linear-gradient(100deg,#0F2A5C,#1A4DBF);'
        f'padding:22px 28px;border-radius:16px;margin-bottom:26px;'
        f'display:flex;align-items:center;gap:18px;box-shadow:0 6px 28px rgba(26,77,191,.35);">'
        f'<span style="font-size:2.2rem;line-height:1;">{icono}</span>'
        f'<div><h2 style="margin:0;font-size:1.35rem;font-weight:800;color:#fff;">{titulo}</h2>{sub_h}</div>'
        f'</div>', unsafe_allow_html=True)


def tarjeta_empleado(emp: dict, ya: bool = False):
    ini = emp["nombre"][0].upper() if emp.get("nombre") else "?"
    bdg = ('<span style="background:#065F46;color:#6EE7B7;padding:5px 14px;border-radius:20px;font-size:.76rem;font-weight:700;">✅ Registrado</span>'
           if ya else
           '<span style="background:#78350F;color:#FCD34D;padding:5px 14px;border-radius:20px;font-size:.76rem;font-weight:700;">⏳ Pendiente</span>')
    r = emp.get("ruta","—") or "—"
    c = emp.get("contratista","—") or "—"
    t = emp.get("tipo_ruta","—") or "—"
    p = emp.get("posicion","—") or "—"
    d = emp.get("dui","—")
    st.markdown(
        f'<div style="background:#1E293B;border-radius:16px;padding:22px 26px;border:1px solid #334155;box-shadow:0 4px 16px rgba(0,0,0,.3);margin:14px 0;">'
        f'<div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap;">'
        f'<div style="width:56px;height:56px;flex-shrink:0;background:linear-gradient(135deg,#3B82F6,#1D4ED8);'
        f'border-radius:16px;display:flex;align-items:center;justify-content:center;font-size:1.5rem;font-weight:900;color:#fff;">{ini}</div>'
        f'<div style="flex:1;min-width:180px;">'
        f'<div style="font-weight:800;font-size:1.06rem;color:#F1F5F9;">{emp["nombre"]}</div>'
        f'<div style="color:#94A3B8;font-size:.82rem;margin-top:3px;">DUI {d} · {p}</div></div>{bdg}</div>'
        f'<div style="height:1px;background:#334155;margin:14px 0;"></div>'
        f'<div style="display:flex;gap:28px;flex-wrap:wrap;">'
        f'<div><div style="font-size:.7rem;text-transform:uppercase;color:#64748B;font-weight:700;">Ruta</div>'
        f'<div style="font-weight:600;color:#CBD5E1;font-size:.9rem;margin-top:2px;">{r}</div></div>'
        f'<div><div style="font-size:.7rem;text-transform:uppercase;color:#64748B;font-weight:700;">Contratista</div>'
        f'<div style="font-weight:600;color:#CBD5E1;font-size:.9rem;margin-top:2px;">{c}</div></div>'
        f'<div><div style="font-size:.7rem;text-transform:uppercase;color:#64748B;font-weight:700;">Tipo Ruta</div>'
        f'<div style="font-weight:600;color:#CBD5E1;font-size:.9rem;margin-top:2px;">{t}</div></div>'
        f'</div></div>', unsafe_allow_html=True)


def sep():
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)


# ── Login ──────────────────────────────────────────────────────────────────────
def pagina_login():
    db = get_db()
    _, col, _ = st.columns([1, 1.1, 1])
    with col:
        st.markdown(
            '<div style="text-align:center;padding:48px 0 24px;">'
            '<div style="width:80px;height:80px;margin:0 auto 20px;'
            'background:linear-gradient(135deg,#1E40AF,#2563EB);border-radius:22px;'
            'display:flex;align-items:center;justify-content:center;font-size:2.2rem;'
            'box-shadow:0 12px 32px rgba(37,99,235,.38);">📋</div>'
            '<h2 style="color:#111827;font-size:1.75rem;font-weight:900;margin:0 0 6px;">Control de Asistencias</h2>'
            '<p style="color:#6B7280;font-size:.92rem;margin:0;">Sistema de Registro de Entrada Matinal</p>'
            '</div>', unsafe_allow_html=True)

        with st.form("login_form"):
            st.markdown('<p style="font-weight:700;color:#111827;font-size:1rem;margin:0 0 12px;">Iniciar sesion</p>', unsafe_allow_html=True)
            usuario    = st.text_input("Usuario",    placeholder="Ingresa tu usuario")
            contrasena = st.text_input("Contrasena", placeholder="••••••••", type="password")
            sep()
            submit = st.form_submit_button("Ingresar al sistema", type="primary", use_container_width=True)

        if submit:
            if not usuario or not contrasena:
                st.warning("Ingresa usuario y contrasena.")
            else:
                sv = db.login(usuario, contrasena)
                if sv:
                    st.session_state.update({
                        "logged_in" : True,
                        "sv_id"     : sv["id"],
                        "sv_nombre" : sv["nombre"],
                        "sv_usuario": sv["usuario"],
                        "sv_limite" : sv["hora_limite"],
                        "pagina"    : "dashboard",
                    })
                    _guardar_sesion(sv["id"])
                    st.rerun()
                else:
                    st.error("Usuario o contrasena incorrectos.")

        st.markdown('<p style="text-align:center;color:#9CA3AF;font-size:.76rem;margin-top:18px;">Problemas para acceder? Contacta al administrador.</p>', unsafe_allow_html=True)


def check_login():
    db = get_db()
    if not st.session_state.get("logged_in"):
        _restaurar_sesion(db)
    if not st.session_state.get("logged_in"):
        pagina_login()
        st.stop()


# ── Sidebar ────────────────────────────────────────────────────────────────────
def sidebar():
    with st.sidebar:
        nombre  = st.session_state.get("sv_nombre", "Supervisor")
        usuario = st.session_state.get("sv_usuario", "")
        limite  = st.session_state.get("sv_limite", "08:00")
        ini     = nombre[0].upper() if nombre else "S"

        st.markdown(
            f'<div style="background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);'
            f'border-radius:14px;padding:14px 16px;margin-bottom:20px;'
            f'display:flex;align-items:center;gap:12px;">'
            f'<div style="width:42px;height:42px;flex-shrink:0;'
            f'background:linear-gradient(135deg,#2563EB,#1D4ED8);border-radius:11px;'
            f'display:flex;align-items:center;justify-content:center;'
            f'font-size:1.1rem;font-weight:800;color:#fff !important;">{ini}</div>'
            f'<div>'
            f'<div style="font-weight:700;font-size:.92rem;color:#fff !important;">{nombre}</div>'
            f'<div style="font-size:.74rem;color:rgba(255,255,255,.45) !important;margin-top:2px;">'
            f'@{usuario} · 🕐 {limite}</div>'
            f'</div></div>', unsafe_allow_html=True)

        st.markdown('<div style="font-size:.63rem;text-transform:uppercase;letter-spacing:1.2px;color:rgba(255,255,255,.3) !important;margin-bottom:8px;padding:0 4px;">Navegacion</div>', unsafe_allow_html=True)

        pagina = st.session_state.get("pagina", "dashboard")
        for key, label in [
            ("dashboard", "🏠  Dashboard"),
            ("registro",  "📋  Registro de Entrada"),
            ("reportes",  "📊  Reportes"),
            ("empleados", "👥  Empleados"),
            ("config",    "⚙️  Configuracion"),
        ]:
            pref = "▍ " if pagina == key else "    "
            if st.button(f"{pref}{label}", key=f"nav_{key}", use_container_width=True):
                st.session_state.pagina = key
                st.rerun()

        st.markdown("<hr style='border-color:rgba(255,255,255,.1);margin:14px 0;'>", unsafe_allow_html=True)
        now = _now()
        st.markdown(
            f'<div style="background:rgba(255,255,255,.04);border-radius:10px;padding:10px 14px;'
            f'text-align:center;color:rgba(255,255,255,.4) !important;font-size:.74rem;line-height:2.1;">'
            f'📅 {now.strftime("%d/%m/%Y")}  ·  🕐 {now.strftime("%H:%M")}</div>',
            unsafe_allow_html=True)
        sep()
        if st.button("🚪  Cerrar sesion", key="logout", use_container_width=True):
            _limpiar_sesion()
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()


# =============================================================================
# PAGINAS
# =============================================================================

def p_dashboard():
    db  = get_db()
    hoy = _today()
    cabecera("📊", "Dashboard", f"Resumen del dia — {hoy.strftime('%d/%m/%Y')}")

    df_hoy    = db.asistencias(hoy, hoy)
    total_emp = len(db.empleados())
    presentes = int(df_hoy["hora_entrada"].notna().sum())
    tardanzas = int((df_hoy["estado"] == "tardanza").sum())
    ausentes  = total_emp - presentes
    pct       = round(presentes / total_emp * 100, 1) if total_emp > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Empleados", total_emp)
    c2.metric("Presentes Hoy", presentes,
              delta=f"{pct}% del total", delta_color="normal" if pct >= 80 else "inverse")
    c3.metric("Ausentes Hoy", ausentes,
              delta=f"-{ausentes}" if ausentes else "Ninguno",
              delta_color="inverse" if ausentes else "off")
    c4.metric("Tardanzas", tardanzas,
              delta=f"+{tardanzas}" if tardanzas else "Sin tardanzas",
              delta_color="inverse" if tardanzas else "off")
    sep()

    col_b = "#10B981" if pct >= 85 else "#F59E0B" if pct >= 60 else "#EF4444"
    st.markdown(
        f'<div style="background:#1E293B;border-radius:16px;padding:20px 26px;'
        f'border:1px solid #334155;box-shadow:0 4px 16px rgba(0,0,0,.25);margin-bottom:20px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
        f'<div><div style="font-weight:700;color:#F1F5F9;font-size:.95rem;">Tasa de asistencia hoy</div>'
        f'<div style="color:#94A3B8;font-size:.82rem;margin-top:2px;">{presentes} de {total_emp} empleados registrados</div></div>'
        f'<div style="font-size:1.9rem;font-weight:900;color:{col_b};">{pct}%</div></div>'
        f'<div style="background:#0F172A;border-radius:8px;height:12px;overflow:hidden;">'
        f'<div style="background:{col_b};height:100%;width:{pct}%;border-radius:8px;box-shadow:0 0 10px {col_b}88;"></div></div>'
        f'<div style="display:flex;gap:24px;margin-top:12px;flex-wrap:wrap;">'
        f'<span style="font-size:.8rem;color:#10B981;font-weight:600;">✅ {presentes - tardanzas} a tiempo</span>'
        f'<span style="font-size:.8rem;color:#F59E0B;font-weight:600;">⏰ {tardanzas} tardanzas</span>'
        f'<span style="font-size:.8rem;color:#EF4444;font-weight:600;">❌ {ausentes} ausentes</span>'
        f'</div></div>', unsafe_allow_html=True)

    col_t, col_a = st.columns([3, 2])
    with col_t:
        st.markdown("#### 📈 Tendencia — Ultimos 7 dias")
        df_w = db.tendencia_semana()
        if not df_w.empty:
            df_w2 = df_w.rename(columns={"presentes": "presente", "tardanzas": "tardanza"})
            df_w2["fecha"] = pd.to_datetime(df_w2["fecha"])
            fig = _bar_trend(df_w2, h=270)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sin datos de los ultimos 7 dias.")

    with col_a:
        df_aus = df_hoy[df_hoy["hora_entrada"].isna()][["nombre","ruta","contratista"]].copy()
        st.markdown(f"#### ❌ Ausentes hoy ({len(df_aus)})")
        if not df_aus.empty:
            df_aus.columns = ["Nombre","Ruta","Contratista"]
            st.dataframe(df_aus, use_container_width=True, hide_index=True,
                         height=min(270, 42 + 38*len(df_aus)))
        else:
            st.markdown(
                '<div style="background:#1E293B;border-radius:14px;padding:30px 20px;'
                'text-align:center;border:1px solid #334155;">'
                '<div style="font-size:2.4rem;margin-bottom:10px;">🎉</div>'
                '<div style="font-weight:700;color:#10B981;font-size:.95rem;">Todos presentes</div>'
                '</div>', unsafe_allow_html=True)
    sep()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 🚌 Registros por Ruta")
        df_r = db.stats_ruta()
        if df_r["Registros"].sum() > 0:
            fig = _hbar_stacked(df_r, "Ruta", h=300)
            if fig: st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sin registros aun.")
    with col2:
        st.markdown("#### 🏢 Distribucion por Contratista")
        df_c = db.stats_contratista()
        df_c = df_c[df_c["Contratista"].str.strip().replace("0","").ne("")]
        if not df_c.empty and df_c["Empleados"].sum() > 0:
            fig2 = _treemap_fig(df_c, "Contratista", "Empleados", h=300)
            if fig2: st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Sin datos de contratistas.")

    df_reg = df_hoy[df_hoy["hora_entrada"].notna()].copy()
    st.markdown(f"#### 📋 Registros de hoy ({len(df_reg)})")
    if not df_reg.empty:
        ds = df_reg[["nombre","ruta","contratista","hora_entrada","estado"]].copy()
        ds.columns = ["Nombre","Ruta","Contratista","Hora","Estado"]
        ds["Estado"] = ds["Estado"].map({"presente":"✅ A tiempo","tardanza":"⏰ Tardanza"})
        st.dataframe(ds, use_container_width=True, hide_index=True)
    else:
        st.info("Aun no hay registros de entrada para hoy.")


def _tab_modo_rapido(db, df_emp, ya_reg, limite, sv_id):
    """Modo kiosco: un empleado a la vez, botón grande, pasa al siguiente solo."""

    # ── Filtros compactos ──────────────────────────────────────────────────────
    f1, f2, f3 = st.columns(3)
    with f1:
        rutas = ["Todas"] + sorted(df_emp["ruta"].dropna().unique().tolist())
        f_ruta = st.selectbox("Ruta:", rutas, key="rp_ruta")
    with f2:
        sv_lista = ["Todos"]
        if "supervisor" in df_emp.columns:
            sv_lista += sorted(df_emp["supervisor"].dropna().replace("", "Sin asignar").unique().tolist())
        f_sv = st.selectbox("Supervisor:", sv_lista, key="rp_sv")
    with f3:
        conts = ["Todos"] + sorted(df_emp["contratista"].dropna().unique().tolist())
        f_cont = st.selectbox("Contratista:", conts, key="rp_cont")

    # Aplicar filtros
    df_f = df_emp.copy()
    if f_ruta != "Todas": df_f = df_f[df_f["ruta"]        == f_ruta]
    if f_sv   != "Todos": df_f = df_f[df_f["supervisor"]  == f_sv]
    if f_cont != "Todos": df_f = df_f[df_f["contratista"] == f_cont]

    pendientes = df_f[~df_f["id"].isin(ya_reg)].reset_index(drop=True)
    total_f    = len(df_f)
    registrados_f = total_f - len(pendientes)

    # ── Barra de progreso ──────────────────────────────────────────────────────
    pct = round(registrados_f / total_f * 100) if total_f > 0 else 0
    col_b = "#10B981" if pct >= 85 else "#F59E0B" if pct >= 50 else "#3B82F6"
    st.markdown(
        f'<div style="background:#1E293B;border-radius:12px;padding:14px 20px;'
        f'border:1px solid #334155;margin:12px 0 20px;">'
        f'<div style="display:flex;justify-content:space-between;margin-bottom:8px;">'
        f'<span style="color:#94A3B8;font-size:.85rem;">Progreso del grupo filtrado</span>'
        f'<span style="color:{col_b};font-weight:800;font-size:1rem;">{pct}% · {registrados_f}/{total_f}</span>'
        f'</div>'
        f'<div style="background:#0F172A;border-radius:6px;height:8px;overflow:hidden;">'
        f'<div style="background:{col_b};width:{pct}%;height:100%;border-radius:6px;'
        f'box-shadow:0 0 8px {col_b}99;transition:width .4s;"></div></div>'
        f'</div>', unsafe_allow_html=True)

    if pendientes.empty:
        st.markdown(
            '<div style="background:#1E293B;border-radius:20px;padding:60px 40px;'
            'text-align:center;border:1px solid #334155;margin-top:20px;">'
            '<div style="font-size:4rem;margin-bottom:16px;">🎉</div>'
            '<div style="font-size:1.4rem;font-weight:800;color:#10B981;margin-bottom:8px;">¡Todos registrados!</div>'
            '<div style="color:#64748B;font-size:.9rem;">No quedan empleados pendientes con estos filtros.</div>'
            '</div>', unsafe_allow_html=True)
        return

    # ── Empleado actual ────────────────────────────────────────────────────────
    # Indice persistente por combinacion de filtros
    key_idx = f"rp_idx_{f_ruta}_{f_sv}_{f_cont}"
    if key_idx not in st.session_state:
        st.session_state[key_idx] = 0
    idx = st.session_state[key_idx] % len(pendientes)
    emp = pendientes.iloc[idx]

    ini     = emp["nombre"][0].upper()
    nombre  = emp["nombre"]
    dui     = emp.get("dui", "—")
    ruta    = emp.get("ruta", "—") or "—"
    cont    = emp.get("contratista", "—") or "—"
    puesto  = emp.get("posicion", "—") or "—"
    sv_nom  = emp.get("supervisor", "") or "—"
    num     = idx + 1
    total_p = len(pendientes)

    st.markdown(
        f'<div style="background:linear-gradient(135deg,#1E293B,#162032);'
        f'border:1px solid #334155;border-radius:24px;padding:36px 40px;'
        f'max-width:680px;margin:0 auto;box-shadow:0 8px 32px rgba(0,0,0,.4);">'

        # Contador
        f'<div style="text-align:center;color:#475569;font-size:.8rem;font-weight:700;'
        f'text-transform:uppercase;letter-spacing:1px;margin-bottom:24px;">'
        f'Empleado {num} de {total_p} pendientes</div>'

        # Avatar + nombre
        f'<div style="display:flex;align-items:center;gap:20px;margin-bottom:24px;">'
        f'<div style="width:72px;height:72px;flex-shrink:0;'
        f'background:linear-gradient(135deg,#3B82F6,#1D4ED8);border-radius:20px;'
        f'display:flex;align-items:center;justify-content:center;'
        f'font-size:2rem;font-weight:900;color:#fff;'
        f'box-shadow:0 4px 16px rgba(59,130,246,.4);">{ini}</div>'
        f'<div>'
        f'<div style="font-size:1.3rem;font-weight:800;color:#F1F5F9;line-height:1.2;">{nombre}</div>'
        f'<div style="color:#64748B;font-size:.85rem;margin-top:4px;">DUI: {dui}</div>'
        f'</div></div>'

        # Detalles en chips
        f'<div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:28px;">'
        f'<span style="background:#0F172A;color:#94A3B8;padding:6px 14px;border-radius:20px;font-size:.8rem;border:1px solid #334155;">🚌 {ruta}</span>'
        f'<span style="background:#0F172A;color:#94A3B8;padding:6px 14px;border-radius:20px;font-size:.8rem;border:1px solid #334155;">🏢 {cont}</span>'
        f'<span style="background:#0F172A;color:#94A3B8;padding:6px 14px;border-radius:20px;font-size:.8rem;border:1px solid #334155;">💼 {puesto}</span>'
        f'<span style="background:#0F172A;color:#94A3B8;padding:6px 14px;border-radius:20px;font-size:.8rem;border:1px solid #334155;">👤 {sv_nom}</span>'
        f'</div>'
        f'</div>', unsafe_allow_html=True)

    # ── Botones de accion ──────────────────────────────────────────────────────
    sep()
    bc1, bc2, bc3 = st.columns([1, 2, 1])
    with bc1:
        if st.button("⏮ Anterior", use_container_width=True, key="rp_prev"):
            st.session_state[key_idx] = (idx - 1) % len(pendientes)
            st.rerun()
    with bc2:
        if st.button("✅  Registrar entrada", type="primary", use_container_width=True, key="rp_reg"):
            ok, msg = db.registrar_entrada(int(emp["id"]), limite, sv_id)
            if ok:
                # No avanzar el indice: el siguiente pendiente tomara este lugar
                st.toast(f"✅ {nombre}")
                st.rerun()
            else:
                st.error(msg)
    with bc3:
        if st.button("Saltar ⏭", use_container_width=True, key="rp_next"):
            st.session_state[key_idx] = (idx + 1) % len(pendientes)
            st.rerun()

    # Minilista de los siguientes pendientes
    sep()
    if len(pendientes) > 1:
        siguientes = pendientes.iloc[(idx + 1):(idx + 4)]
        if not siguientes.empty:
            st.markdown("<div style='color:#475569;font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.5px;margin-bottom:8px;'>Proximos</div>", unsafe_allow_html=True)
            for _, s in siguientes.iterrows():
                st.markdown(
                    f'<div style="background:#1E293B;border-radius:10px;padding:10px 14px;'
                    f'margin-bottom:4px;border:1px solid #273548;display:flex;align-items:center;gap:10px;">'
                    f'<div style="width:30px;height:30px;background:#273548;border-radius:8px;'
                    f'display:flex;align-items:center;justify-content:center;color:#94A3B8;'
                    f'font-weight:700;font-size:.85rem;flex-shrink:0;">{s["nombre"][0].upper()}</div>'
                    f'<div style="color:#CBD5E1;font-size:.85rem;font-weight:500;">{s["nombre"]}</div>'
                    f'<div style="color:#475569;font-size:.78rem;margin-left:auto;">{s.get("ruta","")}</div>'
                    f'</div>', unsafe_allow_html=True)


def p_registro():
    db     = get_db()
    sv_id  = st.session_state.get("sv_id")
    limite = st.session_state.get("sv_limite", "08:00")
    hoy    = date.today()
    cabecera("📋", "Registro de Entrada",
             f"Supervisor: {st.session_state.get('sv_nombre','')}  ·  Hora limite: {limite}  ·  {hoy.strftime('%d/%m/%Y')}")

    df_emp = db.empleados()
    if df_emp.empty:
        st.warning("No hay empleados cargados. Ve a Empleados → Cargar Excel primero.")
        return

    df_hoy = db.asistencias(hoy, hoy)
    ya_reg = set(df_hoy.loc[df_hoy["hora_entrada"].notna(), "empleado_id"].tolist())
    pend   = len(df_emp) - len(ya_reg)

    c1, c2, c3 = st.columns(3)
    c1.metric("Registrados hoy", len(ya_reg))
    c2.metric("Pendientes", pend, delta=f"-{pend}" if pend else None,
              delta_color="inverse" if pend else "off")
    c3.metric("Hora limite", limite)
    sep()

    tab_dui, tab_pin, tab_rapido, tab_lista = st.tabs(["🔍  Buscar por DUI", "🔢  Buscar por PIN", "⚡  Modo Rápido", "📋  Lista completa"])

    with tab_dui:
        st.markdown("**Ingresa el DUI del empleado (9 digitos)**")
        ci, cb = st.columns([4, 1])
        with ci:
            dui = st.text_input("DUI", label_visibility="collapsed",
                                placeholder="Ej: 061859412", key="dui_input")
        with cb:
            buscar = st.button("Buscar", type="primary", use_container_width=True, key="btn_dui")

        if dui and (buscar or st.session_state.get("_dui_prev") != dui):
            st.session_state["_dui_prev"] = dui
            emp = db.buscar_por_dui(dui)
            if emp:
                ya = emp["id"] in ya_reg
                tarjeta_empleado(emp, ya)
                if not ya:
                    col_op, col_reg = st.columns([2, 1])
                    with col_op:
                        usar = st.checkbox("Usar hora actual", value=True, key="dui_ahora")
                        hora_m = None
                        if not usar:
                            hora_m = st.time_input("Hora:", key="dui_hora", value=_now().time())
                    with col_reg:
                        sep()
                        if st.button("✅ Registrar", type="primary", use_container_width=True, key="dui_reg"):
                            ok, msg = db.registrar_entrada(emp["id"], limite, sv_id, hora_m)
                            if ok:
                                st.success(msg); st.balloons()
                                st.session_state["_dui_prev"] = ""; time.sleep(1.2); st.rerun()
                            else:
                                st.error(msg)
            else:
                st.error("No se encontro ningun empleado con ese DUI.")

    with tab_pin:
        st.markdown("**Ingresa el PIN del empleado**")
        ci, cb = st.columns([4, 1])
        with ci:
            pin_in = st.text_input("PIN", label_visibility="collapsed",
                                   placeholder="PIN asignado", key="pin_input")
        with cb:
            buscar_p = st.button("Buscar", type="primary", use_container_width=True, key="btn_pin")

        if pin_in and (buscar_p or st.session_state.get("_pin_prev") != pin_in):
            st.session_state["_pin_prev"] = pin_in
            emp = db.buscar_por_pin(pin_in)
            if emp:
                ya = emp["id"] in ya_reg
                tarjeta_empleado(emp, ya)
                if not ya:
                    usar_p = st.checkbox("Usar hora actual", value=True, key="pin_ahora")
                    hora_mp = None
                    if not usar_p:
                        hora_mp = st.time_input("Hora:", key="pin_hora", value=_now().time())
                    if st.button("✅ Registrar", type="primary", key="pin_reg"):
                        ok, msg = db.registrar_entrada(emp["id"], limite, sv_id, hora_mp)
                        if ok:
                            st.success(msg); st.balloons()
                            st.session_state["_pin_prev"] = ""; time.sleep(1.2); st.rerun()
                        else:
                            st.error(msg)
            else:
                st.error("No se encontro ningun empleado con ese PIN.")

    with tab_rapido:
        _tab_modo_rapido(db, df_emp, ya_reg, limite, sv_id)

    with tab_lista:
        cf1, cf2, cf3, cf4 = st.columns([2, 2, 2, 1])
        with cf1:
            rutas  = ["Todas"] + sorted(df_emp["ruta"].dropna().unique().tolist())
            f_ruta = st.selectbox("Filtrar por Ruta:", rutas, key="lista_ruta")
        with cf2:
            conts  = ["Todos"] + sorted(df_emp["contratista"].dropna().unique().tolist())
            f_cont = st.selectbox("Filtrar por Contratista:", conts, key="lista_cont")
        with cf3:
            # Supervisor viene de la columna del Excel importado
            sv_lista = ["Todos"]
            if "supervisor" in df_emp.columns:
                sv_lista += sorted(df_emp["supervisor"].dropna().replace("","—no asignado—").unique().tolist())
            f_sv = st.selectbox("Supervisor:", sv_lista, key="lista_sv")
        with cf4:
            st.markdown("<br>", unsafe_allow_html=True)
            solo_p = st.checkbox("Solo pendientes", value=True, key="solo_pend")

        df_f = df_emp.copy()
        if f_ruta != "Todas": df_f = df_f[df_f["ruta"]        == f_ruta]
        if f_cont != "Todos": df_f = df_f[df_f["contratista"] == f_cont]
        if f_sv   != "Todos": df_f = df_f[df_f["supervisor"]  == f_sv]
        if solo_p:            df_f = df_f[~df_f["id"].isin(ya_reg)]

        pend_f        = df_f[~df_f["id"].isin(ya_reg)]
        pendientes_ids = pend_f["id"].tolist()

        # ── Procesar flags ANTES de renderizar checkboxes ──────────────────────
        if st.session_state.pop("_flag_sel_all", False):
            for eid in pendientes_ids:
                st.session_state[f"chk_{eid}"] = True
        if st.session_state.pop("_flag_desel_all", False):
            for eid in pendientes_ids:
                st.session_state[f"chk_{eid}"] = False

        # ── Barra de acciones rápidas ──────────────────────────────────────────
        ba1, ba2, ba3, ba4 = st.columns([2, 2, 2, 2])
        with ba1:
            st.caption(f"**{len(df_f)}** mostrados  ·  **{len(pend_f)}** pendientes  ·  **{len(ya_reg)}** registrados hoy")
        with ba2:
            if st.button("☑️ Seleccionar todos", use_container_width=True, key="sel_todos_btn"):
                st.session_state["_flag_sel_all"] = True
                st.rerun()
        with ba3:
            if st.button("⬜ Deseleccionar todos", use_container_width=True, key="desel_todos_btn"):
                st.session_state["_flag_desel_all"] = True
                st.rerun()
        with ba4:
            if st.button("⚡ Registrar todos pendientes", type="primary", use_container_width=True, key="reg_todos_btn"):
                ok_c = err_c = 0
                for eid in pendientes_ids:
                    ok, _ = db.registrar_entrada(eid, limite, sv_id)
                    if ok: ok_c += 1
                    else:  err_c += 1
                if ok_c: st.success(f"✅ {ok_c} empleados registrados.")
                if err_c: st.warning(f"{err_c} ya tenian registro.")
                time.sleep(.6); st.rerun()

        if df_f.empty:
            st.info("No hay empleados con esos filtros.")
            return

        sep()

        # ── Encabezado de tabla ────────────────────────────────────────────────
        hdr = st.columns([.4, 3.2, 2, 2.5, 1.8, 1.6])
        for h, c in zip(["", "Nombre", "Ruta", "Contratista", "DUI", "Accion"], hdr):
            c.markdown(f"<div style='font-size:.75rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:.5px;padding:0 4px;'>{h}</div>", unsafe_allow_html=True)
        st.markdown("<div style='height:1px;background:#334155;margin:6px 0 4px;'></div>", unsafe_allow_html=True)

        # ── Filas ──────────────────────────────────────────────────────────────
        sel_bulk = []
        for _, emp in df_f.iterrows():
            ya   = emp["id"] in ya_reg
            cols = st.columns([.4, 3.2, 2, 2.5, 1.8, 1.6])

            with cols[0]:
                if not ya:
                    if st.checkbox("", key=f"chk_{emp['id']}"):
                        sel_bulk.append(emp["id"])
                else:
                    st.markdown("<div style='padding:8px 4px;color:#10B981;font-size:1.1rem;'>✅</div>", unsafe_allow_html=True)

            cols[1].markdown(f"<div style='padding:6px 4px;font-size:.88rem;color:#F1F5F9;font-weight:500;'>{emp['nombre']}</div>", unsafe_allow_html=True)
            cols[2].markdown(f"<div style='padding:6px 4px;font-size:.82rem;color:#94A3B8;'>{emp.get('ruta','')}</div>", unsafe_allow_html=True)
            cols[3].markdown(f"<div style='padding:6px 4px;font-size:.82rem;color:#94A3B8;'>{emp.get('contratista','')}</div>", unsafe_allow_html=True)
            cols[4].markdown(f"<div style='padding:6px 4px;font-size:.82rem;color:#94A3B8;'>{emp.get('dui','')}</div>", unsafe_allow_html=True)

            with cols[5]:
                if not ya:
                    if st.button("✅", key=f"reg1_{emp['id']}", help=f"Registrar a {emp['nombre']} ahora"):
                        ok, msg = db.registrar_entrada(emp["id"], limite, sv_id)
                        if ok:
                            st.session_state["_ultimo_reg"]  = emp["nombre"]
                            st.session_state["_scroll_down"] = True
                            st.rerun()
                        else:
                            st.error(msg)
                else:
                    st.markdown("<div style='padding:6px 4px;font-size:.75rem;color:#10B981;font-weight:600;'>Registrado</div>", unsafe_allow_html=True)

            st.markdown("<div style='height:1px;background:#1E293B;margin:1px 0;'></div>", unsafe_allow_html=True)

        # ── Acciones sobre seleccionados ───────────────────────────────────────
        if sel_bulk:
            sep()
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"<div style='padding:10px 0;color:#94A3B8;font-size:.88rem;'><b style='color:#F1F5F9;'>{len(sel_bulk)}</b> empleados seleccionados</div>", unsafe_allow_html=True)
            with c2:
                if st.button("✅ Registrar seleccionados", type="primary", use_container_width=True, key="reg_sel_btn"):
                    ok_c = err_c = 0
                    for eid in sel_bulk:
                        ok, _ = db.registrar_entrada(eid, limite, sv_id)
                        if ok: ok_c += 1
                        else:  err_c += 1
                    st.session_state["_flag_desel_all"] = True
                    if ok_c: st.success(f"✅ {ok_c} empleados registrados.")
                    if err_c: st.warning(f"{err_c} ya tenian registro.")
                    time.sleep(.6); st.rerun()

        # Toast + auto-scroll al fondo tras registrar con botón rápido
        if st.session_state.get("_ultimo_reg"):
            st.toast(f"✅ {st.session_state.pop('_ultimo_reg')} registrado")
        if st.session_state.pop("_scroll_down", False):
            components.html("""
            <script>
                // Espera a que Streamlit termine de renderizar y hace scroll al fondo
                setTimeout(function() {
                    var main = window.parent.document.querySelector('[data-testid="stAppViewBlockContainer"]');
                    if (main) main.scrollTop = main.scrollHeight;
                }, 120);
            </script>
            """, height=0)


def _hbar_stacked(df, y_col, h=None):
    """Barras horizontales apiladas A_tiempo/Tardanzas, ordenadas por total."""
    df = df[(df["A_tiempo"] > 0) | (df["Tardanzas"] > 0)].copy()
    if df.empty:
        return None
    df["_total"] = df["A_tiempo"] + df["Tardanzas"]
    df = df.sort_values("_total", ascending=True)
    n = len(df)
    if h is None:
        h = max(300, 60 + n * 46)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=df[y_col], x=df["A_tiempo"], name="A tiempo",
        orientation="h", marker_color=_COL["presente"], marker_line_width=0,
        hovertemplate="<b>%{y}</b><br>A tiempo: <b>%{x}</b><extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=df[y_col], x=df["Tardanzas"], name="Tardanzas",
        orientation="h", marker_color=_COL["tardanza"], marker_line_width=0,
        hovertemplate="<b>%{y}</b><br>Tardanzas: <b>%{x}</b><extra></extra>",
    ))
    _fig(fig, h, barmode="stack",
         xaxis=dict(title="Personas", tickfont=dict(size=10)),
         yaxis=dict(title=None, tickfont=dict(size=10.5, color="#E2E8F0"), automargin=True))
    return fig


def _lollipop_pct(df, y_col, h=None):
    """Lollipop horizontal de % puntualidad por grupo."""
    df = df[df["Registros"] > 0].copy()
    if df.empty:
        return None
    df["Pct"] = (df["A_tiempo"] / df["Registros"] * 100).round(1)
    df = df.sort_values("Pct", ascending=True)
    n = len(df)
    if h is None:
        h = max(300, 60 + n * 46)
    colors = ["#10B981" if p >= 80 else "#F59E0B" if p >= 60 else "#EF4444" for p in df["Pct"]]
    y_idx  = list(range(n))
    fig    = go.Figure()
    for i, (_, row) in enumerate(df.iterrows()):
        fig.add_shape(type="line",
            x0=0, x1=row["Pct"], y0=i, y1=i,
            line=dict(color=colors[i], width=2.5))
    fig.add_trace(go.Scatter(
        x=df["Pct"], y=y_idx,
        mode="markers+text",
        marker=dict(size=15, color=colors, line=dict(color="#0F172A", width=2)),
        text=[f"{p:.0f}%" for p in df["Pct"]],
        textposition="middle right",
        textfont=dict(size=10, color="#F1F5F9"),
        customdata=df[y_col],
        hovertemplate="<b>%{customdata}</b><br>Puntualidad: <b>%{x:.1f}%</b><extra></extra>",
        showlegend=False,
    ))
    avg = df["Pct"].mean()
    fig.add_vline(x=avg, line_dash="dot", line_color="#64748B", line_width=1.5,
                  annotation_text=f"Prom {avg:.0f}%",
                  annotation_position="top right",
                  annotation_font=dict(size=10, color="#94A3B8"))
    _fig(fig, h,
         xaxis=dict(title="% Puntualidad", range=[0, 125], tickfont=dict(size=10),
                    ticksuffix="%"),
         yaxis=dict(title=None, tickvals=y_idx, ticktext=df[y_col].tolist(),
                    tickfont=dict(size=10.5, color="#E2E8F0"), automargin=True))
    return fig


def _bar_trend(por_dia, h=380, date_fmt="%d/%m"):
    """Barras apiladas diarias con totales anotados encima de cada barra."""
    fig = go.Figure()
    fechas = por_dia["fecha"].dt.strftime(date_fmt) if hasattr(por_dia["fecha"].iloc[0], "strftime") else por_dia["fecha"]
    fig.add_trace(go.Bar(
        x=fechas, y=por_dia["presente"],
        name="A tiempo", marker_color=_COL["presente"], marker_line_width=0,
        hovertemplate="<b>%{x}</b><br>A tiempo: <b>%{y}</b><extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=fechas, y=por_dia["tardanza"],
        name="Tardanzas", marker_color=_COL["tardanza"], marker_line_width=0,
        hovertemplate="<b>%{x}</b><br>Tardanzas: <b>%{y}</b><extra></extra>",
    ))
    totales = por_dia["presente"] + por_dia["tardanza"]
    for i, (f, t) in enumerate(zip(fechas, totales)):
        if t > 0:
            fig.add_annotation(x=f, y=t, text=str(int(t)),
                               showarrow=False, yshift=8,
                               font=dict(size=10, color="#CBD5E1"))
    avg = totales.mean()
    fig.add_hline(y=avg, line_dash="dot", line_color="#64748B", line_width=1.5,
                  annotation_text=f"Prom {avg:.0f} /dia",
                  annotation_position="top left",
                  annotation_font=dict(size=10, color="#94A3B8"))
    _fig(fig, h, barmode="stack", bargap=0.25,
         xaxis=dict(title=None, tickfont=dict(size=10), tickangle=-30),
         yaxis=dict(title="Personas", tickfont=dict(size=11)))
    return fig


def _treemap_fig(df, label_col, value_col, h=360):
    """Treemap de distribucion de empleados por agrupacion."""
    df = df[df[value_col] > 0].copy()
    if df.empty:
        return None
    blues = ["#1E3A5F","#1D4ED8","#2563EB","#3B82F6","#60A5FA","#93C5FD","#BFDBFE","#DBEAFE"]
    fig = go.Figure(go.Treemap(
        labels=df[label_col],
        values=df[value_col],
        parents=[""] * len(df),
        textinfo="label+value+percent root",
        textfont=dict(size=13, color="#F1F5F9"),
        marker=dict(
            colors=df[value_col],
            colorscale=[[i/(len(blues)-1), c] for i,c in enumerate(blues)],
            line=dict(width=2, color="#0F172A"),
        ),
        hovertemplate="<b>%{label}</b><br>Empleados: <b>%{value}</b><br>(%{percentRoot:.1%})<extra></extra>",
    ))
    fig.update_layout(height=h, **{**_LAY, "margin": dict(t=10, b=10, l=10, r=10)})
    return fig


def p_reportes():
    db = get_db()
    cabecera("📊", "Reportes y Analisis", "Estadisticas por periodo, ruta, contratista y supervisor")

    # ── Filtros globales ──────────────────────────────────────────────────────
    cf1, cf2, cf3 = st.columns([2, 2, 1])
    with cf1: fi = st.date_input("Desde:", value=_today() - timedelta(days=30))
    with cf2: ff = st.date_input("Hasta:", value=_today())
    with cf3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📥 Exportar Excel", type="primary", use_container_width=True):
            buf = db.exportar_excel(fi, ff)
            st.download_button("⬇️ Descargar", data=buf,
                               file_name=f"reporte_{fi}_{ff}.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    sep()

    # ── Datos base ────────────────────────────────────────────────────────────
    df_all = db.asistencias(fi, ff)
    df_reg = df_all[df_all["hora_entrada"].notna()].copy()
    df_r   = db.stats_ruta(fi, ff)
    df_c   = db.stats_contratista(fi, ff)
    df_sv  = db.stats_supervisor_hc(fi, ff)
    df_hor = db.distribucion_horaria(fi, ff)

    # Filtrar contratistas invalidos (vacios o "0")
    df_c = df_c[df_c["Contratista"].str.strip().replace("0","").ne("")]

    total_reg  = len(df_reg)
    a_tiempo   = int((df_reg["estado"] == "presente").sum()) if not df_reg.empty else 0
    tardanzas  = int((df_reg["estado"] == "tardanza").sum()) if not df_reg.empty else 0
    pct_punt   = round(a_tiempo / total_reg * 100, 1) if total_reg > 0 else 0

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📈 Tendencia", "👤 Por Supervisor", "🚌 Por Ruta",
        "🏢 Por Contratista", "📋 Detalle", "🏆 Ranking"
    ])

    # ── TAB 1: Tendencia ──────────────────────────────────────────────────────
    with tab1:
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total registros",   total_reg)
        c2.metric("A tiempo",  a_tiempo)
        c3.metric("Tardanzas", tardanzas,
                  delta=f"+{tardanzas}" if tardanzas else None,
                  delta_color="inverse" if tardanzas else "off")
        c4.metric("Puntualidad", f"{pct_punt}%",
                  delta_color="normal" if pct_punt >= 80 else "inverse")
        sep()

        if not df_reg.empty:
            df_t = df_reg.copy()
            df_t["fecha"] = pd.to_datetime(df_t["fecha"])
            por_dia = (df_t.groupby(["fecha","estado"]).size().reset_index(name="n")
                         .pivot(index="fecha", columns="estado", values="n").fillna(0).reset_index())
            por_dia.columns.name = None
            if "presente" not in por_dia.columns: por_dia["presente"] = 0
            if "tardanza" not in por_dia.columns: por_dia["tardanza"] = 0

            st.markdown("#### 📈 Asistencia diaria")
            fig = _bar_trend(por_dia, h=390)
            st.plotly_chart(fig, use_container_width=True)

            # Distribucion horaria
            if not df_hor.empty:
                sep()
                st.markdown("#### 🕐 Distribucion horaria de llegadas")
                df_h2 = df_hor.copy()
                df_h2["Hora_label"] = df_h2["Hora"].apply(lambda hh: f"{hh:02d}:00")
                # Lollipop horario
                n_h = len(df_h2)
                fig2 = go.Figure()
                totales_h = df_h2["A_tiempo"] + df_h2["Tardanzas"]
                for i, (_, row) in enumerate(df_h2.iterrows()):
                    fig2.add_shape(type="line",
                        x0=row["Hora_label"], x1=row["Hora_label"],
                        y0=0, y1=row["A_tiempo"] + row["Tardanzas"],
                        line=dict(color="#3B82F6", width=3))
                fig2.add_trace(go.Scatter(
                    x=df_h2["Hora_label"], y=totales_h,
                    mode="markers",
                    marker=dict(size=14, color="#3B82F6", line=dict(color="#0F172A", width=2)),
                    hovertemplate="<b>%{x}</b><br>Total: <b>%{y}</b><extra></extra>",
                    showlegend=False,
                ))
                fig2.add_trace(go.Bar(
                    x=df_h2["Hora_label"], y=df_h2["A_tiempo"],
                    name="A tiempo", marker_color=_COL["presente"],
                    marker_line_width=0, opacity=0.3,
                    hovertemplate="<b>%{x}</b><br>A tiempo: <b>%{y}</b><extra></extra>",
                ))
                fig2.add_trace(go.Bar(
                    x=df_h2["Hora_label"], y=df_h2["Tardanzas"],
                    name="Tardanzas", marker_color=_COL["tardanza"],
                    marker_line_width=0, opacity=0.3,
                    hovertemplate="<b>%{x}</b><br>Tardanzas: <b>%{y}</b><extra></extra>",
                ))
                _fig(fig2, 300, barmode="stack", bargap=0.35,
                     xaxis=dict(title="Hora de llegada", tickfont=dict(size=11)),
                     yaxis=dict(title="Personas", tickfont=dict(size=11)))
                st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Sin registros para el periodo seleccionado.")

    # ── TAB 2: Por Supervisor (HC) ────────────────────────────────────────────
    with tab2:
        if df_sv["Registros"].sum() > 0:
            df_sv_f = df_sv[df_sv["Registros"] > 0]
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### Registros a tiempo vs tardanzas")
                fig = _hbar_stacked(df_sv_f, "Supervisor")
                if fig: st.plotly_chart(fig, use_container_width=True)
            with c2:
                st.markdown("#### % Puntualidad por supervisor")
                fig2 = _lollipop_pct(df_sv_f, "Supervisor")
                if fig2: st.plotly_chart(fig2, use_container_width=True)
            sep()
            df_sv_show = df_sv_f.copy()
            df_sv_show["Puntualidad %"] = (df_sv_show["A_tiempo"] / df_sv_show["Registros"].replace(0,1) * 100).round(1)
            st.dataframe(df_sv_show, use_container_width=True, hide_index=True)
        else:
            st.info("Sin registros para el periodo.")

    # ── TAB 3: Por Ruta ───────────────────────────────────────────────────────
    with tab3:
        df_r_f = df_r[df_r["Registros"] > 0]
        if not df_r_f.empty:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### Registros a tiempo vs tardanzas")
                fig = _hbar_stacked(df_r_f, "Ruta")
                if fig: st.plotly_chart(fig, use_container_width=True)
            with c2:
                st.markdown("#### % Puntualidad por ruta")
                fig2 = _lollipop_pct(df_r_f, "Ruta")
                if fig2: st.plotly_chart(fig2, use_container_width=True)
            sep()
            df_r_show = df_r_f.copy()
            df_r_show["Puntualidad %"] = (df_r_show["A_tiempo"] / df_r_show["Registros"].replace(0,1) * 100).round(1)
            st.dataframe(df_r_show, use_container_width=True, hide_index=True)
        else:
            st.info("Sin registros de rutas para el periodo.")

    # ── TAB 4: Por Contratista ────────────────────────────────────────────────
    with tab4:
        df_c_f = df_c[df_c["Registros"] > 0] if not df_c.empty else df_c
        if not df_c_f.empty:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### Registros a tiempo vs tardanzas")
                fig = _hbar_stacked(df_c_f, "Contratista")
                if fig: st.plotly_chart(fig, use_container_width=True)
            with c2:
                st.markdown("#### Distribucion de empleados")
                fig2 = _treemap_fig(df_c, "Contratista", "Empleados")
                if fig2: st.plotly_chart(fig2, use_container_width=True)
            sep()
            df_c_show = df_c_f.copy()
            df_c_show["Puntualidad %"] = (df_c_show["A_tiempo"] / df_c_show["Registros"].replace(0,1) * 100).round(1)
            st.dataframe(df_c_show, use_container_width=True, hide_index=True)
        else:
            st.info("Sin datos de contratistas.")

    # ── TAB 5: Detalle ────────────────────────────────────────────────────────
    with tab5:
        if not df_reg.empty:
            cf1, cf2, cf3, cf4 = st.columns(4)
            with cf1:
                svs_d = ["Todos"] + sorted(df_reg["ruta"].dropna().unique().tolist())
                rf = st.selectbox("Ruta:", svs_d, key="det_ruta")
            with cf2:
                conts_d = ["Todos"] + sorted(df_reg["contratista"].dropna().unique().tolist())
                cf2v = st.selectbox("Contratista:", conts_d, key="det_cont")
            with cf3:
                ef = st.selectbox("Estado:", ["Todos","presente","tardanza"], key="det_est")
            with cf4:
                st.markdown("<br>", unsafe_allow_html=True)
                st.caption(f"{len(df_reg)} registros totales")
            df_det = df_reg.copy()
            if rf   != "Todas" and rf != "Todos": df_det = df_det[df_det["ruta"]        == rf]
            if cf2v != "Todos":                   df_det = df_det[df_det["contratista"] == cf2v]
            if ef   != "Todos":                   df_det = df_det[df_det["estado"]      == ef]
            if not df_det.empty:
                ds = df_det[["fecha","nombre","ruta","contratista","dui","hora_entrada","estado"]].copy()
                ds["estado"] = ds["estado"].map({"presente":"✅ A tiempo","tardanza":"⏰ Tardanza"})
                ds.columns   = ["Fecha","Nombre","Ruta","Contratista","DUI","Hora","Estado"]
                st.caption(f"{len(ds)} registros con filtros aplicados")
                st.dataframe(ds, use_container_width=True, hide_index=True)
            else:
                st.info("Sin resultados con esos filtros.")
        else:
            st.info("Sin registros para el periodo.")

    # ── TAB 6: Ranking ────────────────────────────────────────────────────────
    with tab6:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### ⏰ Top 10 — Mas tardanzas")
            df_tard = db.top_tardanzas(10)
            if not df_tard.empty:
                df_ts = df_tard.sort_values("Tardanzas", ascending=True)
                y_idx = list(range(len(df_ts)))
                t_colors = ["#EF4444" if v >= 5 else "#F97316" if v >= 3 else "#F59E0B"
                            for v in df_ts["Tardanzas"]]
                fig = go.Figure()
                for i, (_, row) in enumerate(df_ts.iterrows()):
                    fig.add_shape(type="line",
                        x0=0, x1=row["Tardanzas"], y0=i, y1=i,
                        line=dict(color=t_colors[i], width=3))
                fig.add_trace(go.Scatter(
                    x=df_ts["Tardanzas"], y=y_idx,
                    mode="markers+text",
                    marker=dict(size=18, color=t_colors, line=dict(color="#0F172A", width=2)),
                    text=df_ts["Tardanzas"].astype(str),
                    textposition="middle right",
                    textfont=dict(size=11, color="#F1F5F9"),
                    customdata=df_ts["Nombre"],
                    hovertemplate="<b>%{customdata}</b><br>Tardanzas: <b>%{x}</b><extra></extra>",
                    showlegend=False,
                ))
                _fig(fig, 420,
                     xaxis=dict(title="Tardanzas", tickfont=dict(size=10)),
                     yaxis=dict(title=None, tickvals=y_idx, ticktext=df_ts["Nombre"].tolist(),
                                tickfont=dict(size=10), automargin=True))
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(df_tard, use_container_width=True, hide_index=True)
            else:
                st.success("Sin tardanzas registradas en el periodo.")
        with c2:
            st.markdown("#### 📅 Asistencia por dia de la semana")
            if not df_reg.empty:
                df_dias = df_reg.copy()
                df_dias["fecha"]   = pd.to_datetime(df_dias["fecha"])
                df_dias["dia_num"] = df_dias["fecha"].dt.dayofweek
                dias_m = {0:"Lunes",1:"Martes",2:"Miercoles",3:"Jueves",4:"Viernes",5:"Sabado",6:"Domingo"}
                df_dias["dia"] = df_dias["dia_num"].map(dias_m)
                resumen = (df_dias.groupby(["dia_num","dia","estado"]).size()
                           .reset_index(name="n")
                           .pivot(index=["dia_num","dia"], columns="estado", values="n")
                           .fillna(0).reset_index().sort_values("dia_num"))
                resumen.columns.name = None
                if "presente" not in resumen.columns: resumen["presente"] = 0
                if "tardanza" not in resumen.columns: resumen["tardanza"] = 0
                totales_d = resumen["presente"] + resumen["tardanza"]
                max_d = max(totales_d.max(), 1)
                bar_colors = [f"rgba(59,130,246,{0.45 + 0.55*(v/max_d):.2f})" for v in totales_d]
                fig2 = go.Figure()
                fig2.add_trace(go.Bar(
                    x=resumen["dia"], y=resumen["presente"],
                    name="A tiempo", marker_color=_COL["presente"],
                    marker_line_width=0,
                    hovertemplate="<b>%{x}</b><br>A tiempo: <b>%{y}</b><extra></extra>",
                ))
                fig2.add_trace(go.Bar(
                    x=resumen["dia"], y=resumen["tardanza"],
                    name="Tardanzas", marker_color=_COL["tardanza"],
                    marker_line_width=0,
                    hovertemplate="<b>%{x}</b><br>Tardanzas: <b>%{y}</b><extra></extra>",
                ))
                # Total annotation on each bar
                for i, (_, row) in enumerate(resumen.iterrows()):
                    total_d = int(row["presente"] + row["tardanza"])
                    if total_d > 0:
                        fig2.add_annotation(
                            x=row["dia"], y=total_d,
                            text=str(total_d),
                            showarrow=False,
                            yshift=8,
                            font=dict(size=10, color="#CBD5E1"),
                        )
                _fig(fig2, 420, barmode="stack", bargap=0.25,
                     xaxis=dict(title=None, tickfont=dict(size=11)),
                     yaxis=dict(title="Registros", tickfont=dict(size=11)))
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("Sin datos para el periodo.")


def p_empleados():
    db = get_db()
    cabecera("👥", "Gestion de Empleados", "Visualiza, busca, edita e importa el personal")
    tab1, tab2, tab3 = st.tabs(["📋 Listado", "🔍 Buscar / Editar", "📥 Cargar Excel"])

    with tab1:
        df = db.empleados()
        if not df.empty:
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Total activos",    len(df))
            c2.metric("Rutas",            df["ruta"].nunique())
            c3.metric("Contratistas",     df["contratista"].nunique())
            c4.metric("Con PIN",          int(df["pin"].notna().sum()))
            sep()
            co1,co2 = st.columns(2)
            with co1: fr = st.selectbox("Filtrar ruta:", ["Todas"]+sorted(df["ruta"].unique().tolist()), key="emp_ruta")
            with co2: fc = st.selectbox("Filtrar contratista:", ["Todos"]+sorted(df["contratista"].unique().tolist()), key="emp_cont")
            df_f = df.copy()
            if fr != "Todas": df_f = df_f[df_f["ruta"]        == fr]
            if fc != "Todos": df_f = df_f[df_f["contratista"] == fc]
            cols_show = [c for c in ["nombre","supervisor","ruta","tipo_ruta","posicion","contratista","dui","pin"] if c in df_f.columns]
            st.dataframe(df_f[cols_show],
                         use_container_width=True, hide_index=True)
            st.caption(f"Mostrando {len(df_f)} de {len(df)} empleados")
            sep()
            co1,co2 = st.columns(2)
            with co1:
                pr = df.groupby("ruta").size().reset_index(name="n").rename(columns={"ruta":"Ruta","n":"Empleados"})
                pr["A_tiempo"] = pr["Empleados"]
                pr["Tardanzas"] = 0
                fig = _hbar_stacked(pr, "Ruta", h=280)
                if fig:
                    fig.update_traces(showlegend=False)
                    st.plotly_chart(fig, use_container_width=True)
            with co2:
                pc = df.groupby("contratista").size().reset_index(name="n").rename(columns={"contratista":"Contratista","n":"Empleados"})
                fig2 = _treemap_fig(pc, "Contratista", "Empleados", h=280)
                if fig2: st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No hay empleados cargados. Usa la pestana Cargar Excel.")

    with tab2:
        st.markdown("**Busca por nombre, DUI, ruta o contratista**")
        query = st.text_input("Busqueda", label_visibility="collapsed",
                              placeholder="Ej: Juan Perez / 061234567 / Ruta 5", key="emp_search")
        if query and len(query) >= 2:
            df_res = db.buscar_empleados(query)
            if df_res.empty:
                st.info("Sin resultados para esa busqueda.")
            else:
                st.caption(f"{len(df_res)} empleados encontrados")
                for _, emp in df_res.iterrows():
                    with st.expander(f"**{emp['nombre']}** — DUI: {emp['dui']} — {emp['ruta']}"):
                        with st.form(f"edit_{emp['id']}"):
                            c1,c2 = st.columns(2)
                            with c1:
                                e_n  = st.text_input("Nombre",       value=emp["nombre"])
                                e_r  = st.text_input("Ruta",         value=emp["ruta"])
                                e_t  = st.text_input("Tipo de Ruta", value=emp.get("tipo_ruta","") or "")
                                e_sv = st.text_input("Supervisor",   value=emp.get("supervisor","") or "")
                            with c2:
                                e_p   = st.text_input("Puesto",       value=emp.get("posicion","") or "")
                                e_c   = st.text_input("Contratista",  value=emp.get("contratista","") or "")
                                e_pin = st.text_input("PIN",          value=emp.get("pin","") or "")
                            e_d = st.text_input("DUI (9 digitos)", value=emp["dui"])
                            cs,cd = st.columns([3,1])
                            with cs: gd  = st.form_submit_button("💾 Guardar cambios", type="primary", use_container_width=True)
                            with cd: ds2 = st.form_submit_button("🗑️ Desactivar", use_container_width=True)
                        if gd:
                            ok,msg = db.editar_empleado(emp["id"], nombre=e_n.strip(), ruta=e_r.strip(),
                                tipo_ruta=e_t.strip(), posicion=e_p.strip(), contratista=e_c.strip(),
                                supervisor=e_sv.strip(), dui=e_d.strip(), pin=e_pin.strip() or None)
                            if ok: st.success(msg)
                            else:  st.error(msg)
                        if ds2:
                            ok,msg = db.desactivar_empleado(emp["id"])
                            if ok: st.success(msg); st.rerun()
        elif query:
            st.caption("Ingresa al menos 2 caracteres.")
        sep()
        with st.expander("Ver empleados inactivos"):
            df_in = db.empleados_inactivos()
            if df_in.empty:
                st.info("No hay empleados inactivos.")
            else:
                for _,emp in df_in.iterrows():
                    cn,cb3 = st.columns([5,1])
                    cn.write(f"**{emp['nombre']}** — DUI: {emp['dui']} — {emp['ruta']}")
                    if cb3.button("Reactivar", key=f"react_{emp['id']}"):
                        ok,msg = db.reactivar_empleado(emp["id"])
                        if ok: st.success(msg); st.rerun()

    with tab3:
        st.info(
            "**Columnas reconocidas:** NOMBRE COMPLETO EMPLEADO · RUTA · CONTRATISTA · "
            "DUI · PUESTO · ESTATUS · TIPO DE RUTA · PIN\n\n"
            "Solo se importan filas con ESTATUS = ACTIVO. La carga reemplaza todos los empleados actuales."
        )
        archivo = st.file_uploader("Selecciona el archivo Excel:", type=["xlsx","xls"], key="up_excel")
        if archivo:
            try:
                prev = pd.read_excel(archivo)
                st.markdown(f"**Vista previa — {len(prev)} filas, {len(prev.columns)} columnas**")
                st.dataframe(prev.head(8), use_container_width=True)
                sep()
                co1,_ = st.columns([1,2])
                with co1:
                    if st.button("📥 Importar empleados", type="primary", use_container_width=True):
                        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                            tmp.write(archivo.getbuffer())
                            tmp_path = tmp.name
                        ok, msg = db.cargar_excel(tmp_path)
                        try: os.unlink(tmp_path)
                        except OSError: pass
                        if ok: st.success(msg); st.balloons(); time.sleep(1.5); st.rerun()
                        else:  st.error(msg)
            except Exception as e:
                st.error(f"No se pudo leer el archivo: {e}")


def p_config():
    db    = get_db()
    sv_id = st.session_state.get("sv_id")
    cabecera("⚙️", "Configuracion", "Ajustes de cuenta y del sistema")

    tab1, tab2, tab3 = st.tabs(["👤 Mi cuenta", "👥 Supervisores", "🗄️ Base de datos"])

    with tab1:
        c1,c2 = st.columns(2)
        with c1:
            st.markdown("#### Hora limite de entrada")
            st.caption("Define el corte para marcar tardanza. Este valor es especifico para tu usuario.")
            la = st.session_state.get("sv_limite","08:00")
            nh = st.text_input("Hora limite (HH:MM):", value=la, placeholder="Ej: 07:30")
            if st.button("💾 Guardar hora limite", type="primary"):
                try:
                    datetime.strptime(nh.strip(),"%H:%M")
                    ok,msg = db.actualizar_supervisor(sv_id, hora_limite=nh.strip())
                    if ok:
                        st.session_state["sv_limite"] = nh.strip()
                        st.success(f"Hora limite actualizada a {nh.strip()}")
                        time.sleep(.8); st.rerun()
                    else:
                        st.error(msg)
                except ValueError:
                    st.error("Formato invalido. Usa HH:MM (ej: 07:30)")
        with c2:
            st.markdown("#### Cambiar contrasena")
            with st.form("form_pwd"):
                pa  = st.text_input("Contrasena actual",    type="password")
                pn  = st.text_input("Nueva contrasena",     type="password")
                pn2 = st.text_input("Confirmar contrasena", type="password")
                sep()
                if st.form_submit_button("🔑 Cambiar contrasena", type="primary", use_container_width=True):
                    if not all([pa,pn,pn2]):  st.error("Completa todos los campos.")
                    elif pn != pn2:           st.error("Las contrasenas no coinciden.")
                    elif len(pn) < 6:         st.error("Minimo 6 caracteres.")
                    else:
                        ok,msg = db.cambiar_contrasena(sv_id, pa, pn)
                        if ok: st.success(msg)
                        else:  st.error(msg)

    with tab2:
        df_sv = db.supervisores()
        if not df_sv.empty:
            st.markdown("#### Supervisores y sus horarios")
            ds = df_sv[["usuario","nombre","hora_limite","activo"]].copy()
            ds["activo"] = ds["activo"].map({1:"✅ Activo",0:"❌ Inactivo"})
            ds.columns   = ["Usuario","Nombre","Hora Limite","Estado"]
            st.dataframe(ds, use_container_width=True, hide_index=True)
            st.caption("La hora limite de cada supervisor determina el corte de puntualidad en sus registros.")

        st.markdown("---")
        st.markdown("#### Editar hora limite de un supervisor")
        if not df_sv.empty:
            sv_edit = st.selectbox("Selecciona supervisor:", df_sv["nombre"].tolist(), key="sv_edit_sel")
            row_e   = df_sv[df_sv["nombre"] == sv_edit].iloc[0]
            c1,c2   = st.columns([2,1])
            with c1: nueva_h = st.text_input("Nueva hora limite:", value=row_e["hora_limite"], key="sv_edit_hora")
            with c2:
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("Guardar", type="primary", key="sv_edit_btn"):
                    try:
                        datetime.strptime(nueva_h.strip(),"%H:%M")
                        ok,msg = db.actualizar_supervisor(int(row_e["id"]), hora_limite=nueva_h.strip())
                        if ok:
                            st.success(f"Hora limite de {sv_edit} actualizada a {nueva_h.strip()}")
                            if int(row_e["id"]) == sv_id:
                                st.session_state["sv_limite"] = nueva_h.strip()
                            time.sleep(.8); st.rerun()
                        else:
                            st.error(msg)
                    except ValueError:
                        st.error("Formato invalido. Usa HH:MM")

        st.markdown("---")
        st.markdown("#### Agregar nuevo supervisor")
        with st.form("form_add_sv"):
            c1,c2 = st.columns(2)
            with c1:
                nu = st.text_input("Usuario")
                nn = st.text_input("Nombre completo")
            with c2:
                nl  = st.text_input("Hora limite (HH:MM)", value="08:00",
                                    help="Ej: 06:30 para Jose / 07:00 para Bryan y Elmer / 07:30 para Juan")
                np  = st.text_input("Contrasena",           type="password")
                np2 = st.text_input("Confirmar contrasena", type="password")
            sep()
            if st.form_submit_button("➕ Crear supervisor", type="primary", use_container_width=True):
                if not all([nu,nn,np,nl]): st.error("Completa todos los campos.")
                elif np != np2:            st.error("Las contrasenas no coinciden.")
                else:
                    try:
                        datetime.strptime(nl.strip(),"%H:%M")
                        ok,msg = db.agregar_supervisor(nu, np, nn, nl.strip())
                        if ok: st.success(msg); st.rerun()
                        else:  st.error(msg)
                    except ValueError:
                        st.error("Hora limite invalida. Usa HH:MM (ej: 07:30)")

    with tab3:
        df_e = db.empleados()
        d30  = db.asistencias(date.today()-timedelta(days=30), date.today())
        d30r = d30[d30["hora_entrada"].notna()]
        dt   = db.asistencias()
        dtr  = dt[dt["hora_entrada"].notna()]
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Empleados activos",   len(df_e))
        c2.metric("Registros (30 dias)", len(d30r))
        c3.metric("Registros (total)",   len(dtr))
        c4.metric("Supervisores",        len(db.supervisores()))
        st.markdown("---")
        co1,_ = st.columns([1,2])
        with co1:
            if st.button("📦 Generar respaldo Excel", type="primary", use_container_width=True):
                buf = db.exportar_excel()
                st.download_button("⬇️ Descargar respaldo", data=buf,
                                   file_name=f"respaldo_{date.today().strftime('%Y%m%d')}.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    get_db()
    check_login()
    sidebar()
    pagina = st.session_state.get("pagina","dashboard")
    {
        "dashboard": p_dashboard,
        "registro" : p_registro,
        "reportes" : p_reportes,
        "empleados": p_empleados,
        "config"   : p_config,
    }.get(pagina, p_dashboard)()


if __name__ == "__main__":
    main()
