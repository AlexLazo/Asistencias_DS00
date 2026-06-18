"""
app.py  ·  Sistema de Control de Asistencias v4
Ejecutar: streamlit run app.py
"""
import os, time, tempfile
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import DB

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
        now = datetime.now()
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
    hoy = date.today()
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
            fig = go.Figure()
            fig.add_trace(go.Bar(x=df_w["fecha"], y=df_w["presentes"], name="A tiempo",  marker_color=_COL["presente"], opacity=.9))
            fig.add_trace(go.Bar(x=df_w["fecha"], y=df_w["tardanzas"], name="Tardanzas", marker_color=_COL["tardanza"], opacity=.9))
            _fig(fig, 270, barmode="stack", xaxis=dict(tickformat="%d/%m", tickangle=-25),
                 yaxis=dict(title="Personas", gridcolor="#F0F4F8"))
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
            fig = px.bar(df_r, x="Ruta", y=["A_tiempo","Tardanzas"], barmode="stack",
                         color_discrete_map={"A_tiempo":_COL["presente"],"Tardanzas":_COL["tardanza"]})
            _fig(fig, 300, xaxis=dict(tickangle=-30))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sin registros aun.")
    with col2:
        st.markdown("#### 🏢 Por Contratista")
        df_c = db.stats_contratista()
        if not df_c.empty and df_c["Empleados"].sum() > 0:
            fig2 = px.pie(df_c, values="Empleados", names="Contratista",
                          color_discrete_sequence=px.colors.qualitative.Set2, hole=0.46)
            fig2.update_traces(textposition="inside", textinfo="percent+label",
                               marker=dict(line=dict(color="white",width=2)))
            _fig(fig2, 300, showlegend=False)
            st.plotly_chart(fig2, use_container_width=True)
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

    tab_dui, tab_pin, tab_lista = st.tabs(["🔍  Buscar por DUI", "🔢  Buscar por PIN", "📋  Lista de empleados"])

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
                            hora_m = st.time_input("Hora:", key="dui_hora", value=datetime.now().time())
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
                        hora_mp = st.time_input("Hora:", key="pin_hora", value=datetime.now().time())
                    if st.button("✅ Registrar", type="primary", key="pin_reg"):
                        ok, msg = db.registrar_entrada(emp["id"], limite, sv_id, hora_mp)
                        if ok:
                            st.success(msg); st.balloons()
                            st.session_state["_pin_prev"] = ""; time.sleep(1.2); st.rerun()
                        else:
                            st.error(msg)
            else:
                st.error("No se encontro ningun empleado con ese PIN.")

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

        pend_f = df_f[~df_f["id"].isin(ya_reg)]
        st.caption(f"**{len(df_f)}** mostrados  ·  **{len(pend_f)}** pendientes  ·  **{len(ya_reg)}** registrados hoy")

        if df_f.empty:
            st.info("No hay empleados con esos filtros.")
            return

        with st.form("form_lista"):
            hdr = st.columns([.5, 3, 2, 2.5, 2, 2])
            for h, col in zip(["","Nombre","Ruta","Contratista","DUI","Estado"], hdr):
                col.markdown(f"**{h}**")
            st.markdown("<hr style='margin:6px 0 10px;'>", unsafe_allow_html=True)

            sel = []
            for _, emp in df_f.iterrows():
                ya   = emp["id"] in ya_reg
                cols = st.columns([.5, 3, 2, 2.5, 2, 2])
                with cols[0]:
                    if not ya:
                        if st.checkbox("", key=f"chk_{emp['id']}"): sel.append(emp["id"])
                    else:
                        st.markdown("✅")
                cols[1].write(emp["nombre"])
                cols[2].write(emp["ruta"])
                cols[3].write(emp["contratista"])
                cols[4].write(emp["dui"])
                with cols[5]:
                    if ya:
                        st.markdown('<span style="background:#D1FAE5;color:#065F46;padding:3px 10px;border-radius:20px;font-size:.75rem;font-weight:700;">Registrado</span>', unsafe_allow_html=True)
                    else:
                        st.markdown('<span style="background:#FEF3C7;color:#92400E;padding:3px 10px;border-radius:20px;font-size:.75rem;font-weight:700;">Pendiente</span>', unsafe_allow_html=True)

            st.markdown("<hr style='margin:10px 0;'>", unsafe_allow_html=True)
            ca, cb2 = st.columns([1, 2])
            with ca:  todos = st.form_submit_button("Registrar todos pendientes", use_container_width=True)
            with cb2: reg   = st.form_submit_button("✅ Registrar seleccionados", type="primary", use_container_width=True)

        if todos:
            ids  = df_f[~df_f["id"].isin(ya_reg)]["id"].tolist()
            ok_c = err_c = 0
            for eid in ids:
                ok, _ = db.registrar_entrada(eid, limite, sv_id)
                if ok: ok_c += 1
                else:  err_c += 1
            if ok_c:  st.success(f"{ok_c} empleados registrados.")
            if err_c: st.warning(f"{err_c} ya tenian registro.")
            time.sleep(.8); st.rerun()

        if reg:
            if sel:
                ok_c = err_c = 0
                for eid in sel:
                    ok, _ = db.registrar_entrada(eid, limite, sv_id)
                    if ok: ok_c += 1
                    else:  err_c += 1
                if ok_c:  st.success(f"{ok_c} empleados registrados.")
                if err_c: st.warning(f"{err_c} ya tenian registro.")
                time.sleep(.8); st.rerun()
            else:
                st.warning("Selecciona al menos un empleado.")


def p_reportes():
    db = get_db()
    cabecera("📊", "Reportes y Analisis", "Estadisticas por periodo, ruta, contratista y supervisor")

    cf1, cf2, cf3, cf4 = st.columns([2, 2, 2, 1])
    with cf1: fi = st.date_input("Desde:", value=date.today() - timedelta(days=30))
    with cf2: ff = st.date_input("Hasta:", value=date.today())
    with cf3:
        df_sv   = db.supervisores()
        sv_opts = ["Todos"] + df_sv["nombre"].tolist()
        sv_sel  = st.selectbox("Supervisor:", sv_opts, key="rep_sv")
    with cf4:
        st.markdown("<br>", unsafe_allow_html=True)
        gen = st.button("📥 Excel", type="primary", use_container_width=True)

    if gen:
        buf = db.exportar_excel(fi, ff)
        st.download_button("⬇️ Descargar Excel", data=buf,
                           file_name=f"reporte_{fi}_{ff}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    df_all = db.asistencias(fi, ff)
    df_reg = df_all[df_all["hora_entrada"].notna()].copy()

    # Filtrar por supervisor si se selecciono uno
    if sv_sel != "Todos":
        row = df_sv[df_sv["nombre"] == sv_sel]
        if not row.empty:
            sv_id_filtro = int(row.iloc[0]["id"])
            df_reg = df_reg[df_reg["supervisor_id"] == sv_id_filtro]

    df_r = db.stats_ruta(fi, ff)
    df_c = db.stats_contratista(fi, ff)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["📈 Tendencia", "🚌 Por Ruta", "🏢 Por Contratista", "📋 Detalle", "🏆 Ranking"])

    with tab1:
        if not df_reg.empty:
            df_t = df_reg.copy()
            df_t["fecha"] = pd.to_datetime(df_t["fecha"])
            por_dia = df_t.groupby(["fecha","estado"]).size().reset_index(name="n")
            fig = px.bar(por_dia, x="fecha", y="n", color="estado", barmode="stack",
                         color_discrete_map={"presente":_COL["presente"],"tardanza":_COL["tardanza"]},
                         labels={"n":"Personas","fecha":"Fecha","estado":"Estado"})
            _fig(fig, 360, xaxis=dict(tickformat="%d/%m", title=None),
                 yaxis=dict(title="Personas", gridcolor="#F0F4F8"))
            st.plotly_chart(fig, use_container_width=True)
            sep()
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Total registros",   len(df_reg))
            c2.metric("A tiempo",  int((df_reg["estado"]=="presente").sum()))
            c3.metric("Tardanzas", int((df_reg["estado"]=="tardanza").sum()))
            c4.metric("Dias con registro", df_reg["fecha"].nunique())
        else:
            st.info("Sin registros para el periodo y filtros seleccionados.")

    with tab2:
        if df_r["Registros"].sum() > 0:
            c1,c2 = st.columns(2)
            with c1:
                fig = px.bar(df_r, x="Ruta", y=["A_tiempo","Tardanzas"], barmode="stack",
                             color_discrete_map={"A_tiempo":_COL["presente"],"Tardanzas":_COL["tardanza"]})
                _fig(fig, 340, xaxis=dict(tickangle=-30)); st.plotly_chart(fig, use_container_width=True)
            with c2:
                df_r2 = df_r.copy()
                df_r2["Puntualidad %"] = (df_r2["A_tiempo"]/df_r2["Registros"].replace(0,1)*100).round(1)
                fig2 = px.bar(df_r2, x="Ruta", y="Puntualidad %",
                              color="Puntualidad %", color_continuous_scale=["#EF4444","#F59E0B","#10B981"],
                              range_color=[0,100], text="Puntualidad %")
                fig2.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                _fig(fig2, 340, showlegend=False, coloraxis_showscale=False, xaxis=dict(tickangle=-30))
                st.plotly_chart(fig2, use_container_width=True)
            st.dataframe(df_r, use_container_width=True, hide_index=True)
        else:
            st.info("Sin datos de rutas.")

    with tab3:
        if df_c["Registros"].sum() > 0:
            c1,c2 = st.columns(2)
            with c1:
                fig = px.bar(df_c, x="Contratista", y=["A_tiempo","Tardanzas"], barmode="group",
                             color_discrete_map={"A_tiempo":_COL["presente"],"Tardanzas":_COL["tardanza"]})
                _fig(fig, 340, xaxis=dict(tickangle=-30)); st.plotly_chart(fig, use_container_width=True)
            with c2:
                fig2 = px.pie(df_c, values="Empleados", names="Contratista", hole=0.44,
                              color_discrete_sequence=px.colors.qualitative.Set2)
                fig2.update_traces(textposition="inside", textinfo="percent+label",
                                   marker=dict(line=dict(color="white",width=2)))
                _fig(fig2, 340, showlegend=False); st.plotly_chart(fig2, use_container_width=True)
            st.dataframe(df_c, use_container_width=True, hide_index=True)
        else:
            st.info("Sin datos de contratistas.")

    with tab4:
        if not df_reg.empty:
            c1,c2,c3 = st.columns(3)
            with c1:
                rutas_d = ["Todas"] + sorted(df_reg["ruta"].dropna().unique().tolist())
                rf = st.selectbox("Ruta:", rutas_d, key="det_ruta")
            with c2:
                conts_d = ["Todos"] + sorted(df_reg["contratista"].dropna().unique().tolist())
                cf2v = st.selectbox("Contratista:", conts_d, key="det_cont")
            with c3:
                ef = st.selectbox("Estado:", ["Todos","presente","tardanza"], key="det_est")
            df_det = df_reg.copy()
            if rf   != "Todas":  df_det = df_det[df_det["ruta"]        == rf]
            if cf2v != "Todos":  df_det = df_det[df_det["contratista"] == cf2v]
            if ef   != "Todos":  df_det = df_det[df_det["estado"]      == ef]
            st.caption(f"{len(df_det)} registros")
            if not df_det.empty:
                ds = df_det[["fecha","nombre","ruta","contratista","dui","hora_entrada","estado"]].copy()
                ds["estado"] = ds["estado"].map({"presente":"✅ A tiempo","tardanza":"⏰ Tardanza"})
                ds.columns   = ["Fecha","Nombre","Ruta","Contratista","DUI","Hora","Estado"]
                st.dataframe(ds, use_container_width=True, hide_index=True)
            else:
                st.info("Sin resultados con esos filtros.")
        else:
            st.info("Sin registros para el periodo.")

    with tab5:
        c1,c2 = st.columns(2)
        with c1:
            st.markdown("#### ⏰ Top empleados con mas tardanzas")
            df_tard = db.top_tardanzas(10)
            if not df_tard.empty:
                fig = px.bar(df_tard, x="Tardanzas", y="Nombre", orientation="h",
                             color="Tardanzas",
                             color_continuous_scale=["#FEF3C7","#F59E0B","#DC2626"],
                             text="Tardanzas")
                fig.update_traces(textposition="outside")
                _fig(fig, 360, showlegend=False, coloraxis_showscale=False,
                     yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(df_tard, use_container_width=True, hide_index=True)
            else:
                st.success("Sin tardanzas registradas!")
        with c2:
            st.markdown("#### 👨‍💼 Registros por Supervisor")
            df_all_r = db.asistencias(fi, ff)
            df_all_r = df_all_r[df_all_r["hora_entrada"].notna()]
            if not df_all_r.empty and "supervisor_id" in df_all_r.columns:
                sv_nombres = df_sv.set_index("id")["nombre"].to_dict()
                df_all_r["supervisor"] = df_all_r["supervisor_id"].map(sv_nombres).fillna("Sin asignar")
                psv = df_all_r.groupby("supervisor").agg(
                    Registros=("estado","count"),
                    A_tiempo =("estado", lambda x: (x=="presente").sum()),
                    Tardanzas=("estado", lambda x: (x=="tardanza").sum()),
                ).reset_index()
                fig2 = px.bar(psv, x="supervisor", y=["A_tiempo","Tardanzas"], barmode="stack",
                              color_discrete_map={"A_tiempo":_COL["presente"],"Tardanzas":_COL["tardanza"]},
                              labels={"supervisor":"Supervisor","value":"Registros","variable":"Estado"})
                _fig(fig2, 360, xaxis=dict(tickangle=-20)); st.plotly_chart(fig2, use_container_width=True)
                st.dataframe(psv, use_container_width=True, hide_index=True)
            else:
                st.info("Sin datos de supervisores para el periodo.")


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
                pr = df.groupby("ruta").size().reset_index(name="n")
                fig = px.bar(pr, x="ruta", y="n", color="n",
                             color_continuous_scale=["#DBEAFE","#1D4ED8"],
                             labels={"n":"Empleados","ruta":"Ruta"}, text="n")
                fig.update_traces(textposition="outside")
                _fig(fig, 280, showlegend=False, coloraxis_showscale=False, xaxis=dict(tickangle=-30, title=None))
                st.plotly_chart(fig, use_container_width=True)
            with co2:
                pc = df.groupby("contratista").size().reset_index(name="n")
                fig2 = px.pie(pc, values="n", names="contratista", hole=0.44,
                              color_discrete_sequence=px.colors.qualitative.Set2)
                fig2.update_traces(textposition="inside", textinfo="percent+label",
                                   marker=dict(line=dict(color="white",width=2)))
                _fig(fig2, 280, showlegend=False)
                st.plotly_chart(fig2, use_container_width=True)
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
