"""Gráficas Plotly del sistema (todas devuelven una figura o None si no hay datos)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from .theme import COLORES, LAYOUT, estilo_fig


def _bar(x, y, nombre, color, horizontal=False, **kw):
    hover = "<b>%{y}</b><br>" + nombre + ": <b>%{x}</b><extra></extra>" if horizontal else \
            "<b>%{x}</b><br>" + nombre + ": <b>%{y}</b><extra></extra>"
    return go.Bar(x=x, y=y, name=nombre, orientation="h" if horizontal else "v",
                  marker_color=color, marker_line_width=0, hovertemplate=hover, **kw)


def barras_apiladas_h(df: pd.DataFrame, col: str, alto: int | None = None):
    """Barras horizontales A tiempo / Tardanzas por grupo, ordenadas por total."""
    df = df[(df["A_tiempo"] > 0) | (df["Tardanzas"] > 0)].copy()
    if df.empty:
        return None
    df["_t"] = df["A_tiempo"] + df["Tardanzas"]
    df = df.sort_values("_t")
    fig = go.Figure([
        _bar(df["A_tiempo"], df[col], "A tiempo", COLORES["presente"], horizontal=True),
        _bar(df["Tardanzas"], df[col], "Tardanzas", COLORES["tardanza"], horizontal=True),
    ])
    return estilo_fig(fig, alto or max(300, 60 + len(df) * 46), barmode="stack",
                      xaxis=dict(title="Registros", tickfont=dict(size=10)),
                      yaxis=dict(title=None, tickfont=dict(size=10.5, color="#E2E8F0"), automargin=True))


def lollipop(df: pd.DataFrame, col: str, valor: str, titulo_x: str, alto: int | None = None,
             sufijo: str = "%", umbrales=(80, 60), rango=None, color_fn=None):
    df = df.sort_values(valor).reset_index(drop=True)
    if df.empty:
        return None
    alto_u, medio_u = umbrales
    color_fn = color_fn or (lambda v: COLORES["presente"] if v >= alto_u
                            else COLORES["tardanza"] if v >= medio_u else COLORES["ausente"])
    colores = [color_fn(v) for v in df[valor]]
    y = list(range(len(df)))
    fig = go.Figure()
    for i, v in enumerate(df[valor]):
        fig.add_shape(type="line", x0=0, x1=v, y0=i, y1=i, line=dict(color=colores[i], width=2.5))
    fig.add_trace(go.Scatter(
        x=df[valor], y=y, mode="markers+text",
        marker=dict(size=15, color=colores, line=dict(color="#0F172A", width=2)),
        text=[f"{v:.0f}{sufijo}" for v in df[valor]], textposition="middle right",
        textfont=dict(size=10, color="#F1F5F9"), customdata=df[col],
        hovertemplate="<b>%{customdata}</b><br>" + titulo_x + ": <b>%{x}</b><extra></extra>",
        showlegend=False,
    ))
    if sufijo == "%":
        prom = df[valor].mean()
        fig.add_vline(x=prom, line_dash="dot", line_color="#64748B", line_width=1.5,
                      annotation_text=f"Prom {prom:.0f}%", annotation_position="top right",
                      annotation_font=dict(size=10, color="#94A3B8"))
    return estilo_fig(fig, alto or max(300, 60 + len(df) * 46),
                      xaxis=dict(title=titulo_x, range=rango, tickfont=dict(size=10), ticksuffix=sufijo),
                      yaxis=dict(title=None, tickvals=y, ticktext=df[col].tolist(),
                                 tickfont=dict(size=10.5, color="#E2E8F0"), automargin=True))


def puntualidad(df: pd.DataFrame, col: str):
    d = df[df["Registros"] > 0]
    if d.empty:
        return None
    return lollipop(d, col, "Puntualidad %", "% Puntualidad", rango=[0, 125])


def tendencia_diaria(por_dia: pd.DataFrame, alto: int = 380, fmt: str = "%d/%m"):
    """Barras apiladas por día con el total encima."""
    if por_dia.empty:
        return None
    fechas = pd.to_datetime(por_dia["fecha"]).dt.strftime(fmt)
    trazas = [
        _bar(fechas, por_dia["presente"], "A tiempo", COLORES["presente"]),
        _bar(fechas, por_dia["tardanza"], "Tardanzas", COLORES["tardanza"]),
    ]
    if "justificado" in por_dia and por_dia["justificado"].sum() > 0:
        trazas.append(_bar(fechas, por_dia["justificado"], "Justificados", COLORES["justificado"]))
    fig = go.Figure(trazas)
    totales = por_dia["presente"] + por_dia["tardanza"]
    for f, t in zip(fechas, totales, strict=True):
        if t > 0:
            fig.add_annotation(x=f, y=t, text=str(int(t)), showarrow=False, yshift=8,
                               font=dict(size=10, color="#CBD5E1"))
    prom = totales.mean()
    fig.add_hline(y=prom, line_dash="dot", line_color="#64748B", line_width=1.5,
                  annotation_text=f"Prom {prom:.0f} /día", annotation_position="top left",
                  annotation_font=dict(size=10, color="#94A3B8"))
    return estilo_fig(fig, alto, barmode="stack", bargap=0.25,
                      xaxis=dict(title=None, tickfont=dict(size=10), tickangle=-30),
                      yaxis=dict(title="Personas", tickfont=dict(size=11)))


def distribucion_horaria(df_h: pd.DataFrame):
    if df_h.empty:
        return None
    etiquetas = df_h["Hora"].map(lambda h: f"{int(h):02d}:00")
    fig = go.Figure([
        _bar(etiquetas, df_h["A_tiempo"], "A tiempo", COLORES["presente"]),
        _bar(etiquetas, df_h["Tardanzas"], "Tardanzas", COLORES["tardanza"]),
    ])
    return estilo_fig(fig, 300, barmode="stack", bargap=0.35,
                      xaxis=dict(title="Hora de llegada", tickfont=dict(size=11)),
                      yaxis=dict(title="Personas", tickfont=dict(size=11)))


def por_dia_semana(df: pd.DataFrame):
    if df.empty:
        return None
    fig = go.Figure([
        _bar(df["dia"], df["presente"], "A tiempo", COLORES["presente"]),
        _bar(df["dia"], df["tardanza"], "Tardanzas", COLORES["tardanza"]),
    ])
    for _, r in df.iterrows():
        t = int(r["presente"] + r["tardanza"])
        if t:
            fig.add_annotation(x=r["dia"], y=t, text=str(t), showarrow=False, yshift=8,
                               font=dict(size=10, color="#CBD5E1"))
    return estilo_fig(fig, 420, barmode="stack", bargap=0.25,
                      xaxis=dict(title=None, tickfont=dict(size=11)),
                      yaxis=dict(title="Registros", tickfont=dict(size=11)))


def ranking_tardanzas(df: pd.DataFrame):
    if df.empty:
        return None
    return lollipop(df, "Nombre", "Tardanzas", "Tardanzas", alto=420, sufijo="",
                    color_fn=lambda v: "#EF4444" if v >= 5 else "#F97316" if v >= 3 else "#F59E0B")


def treemap(df: pd.DataFrame, etiqueta: str, valor: str, alto: int = 360):
    df = df[df[valor] > 0]
    if df.empty:
        return None
    azules = ["#1E3A5F", "#1D4ED8", "#2563EB", "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE", "#DBEAFE"]
    fig = go.Figure(go.Treemap(
        labels=df[etiqueta], values=df[valor], parents=[""] * len(df),
        textinfo="label+value+percent root", textfont=dict(size=13, color="#F1F5F9"),
        marker=dict(colors=df[valor], colorscale=[[i / (len(azules) - 1), c] for i, c in enumerate(azules)],
                    line=dict(width=2, color="#0F172A")),
        hovertemplate="<b>%{label}</b><br>Empleados: <b>%{value}</b><br>(%{percentRoot:.1%})<extra></extra>",
    ))
    fig.update_layout(height=alto, **{**LAYOUT, "margin": dict(t=10, b=10, l=10, r=10)})
    return fig
