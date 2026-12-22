"""Graphiques interactifs, toujours alimentés par les observations ou les mesures du projet."""

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from src.explainability.explain import LABELS
from app.components import fmt, pct
from app.services import LEVELS

BLUE = "#2563EB"
TEAL = "#16A34A"
RED = "#DC2626"
ORANGE = "#F59E0B"
INK = "#0F172A"
LIGHT = "#E9EEF5"
MONTHS_FR = ["Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin"]


def show(fig, key, height=235, margins=None):
    fig.update_layout(template="none", height=height, separators=", ",
                      font=dict(family="Segoe UI, Arial", color="#52627A", size=12),
                      margin=margins or dict(l=6, r=12, t=10, b=6),
                      plot_bgcolor="white", paper_bgcolor="white",
                      hoverlabel=dict(bgcolor=INK, font_color="white", bordercolor=INK))
    fig.update_yaxes(automargin=True, gridcolor=LIGHT, zeroline=False)
    fig.update_xaxes(automargin=True, showgrid=False, zeroline=False)
    st.plotly_chart(fig, theme=None, key=key, config={"displayModeBar": False, "scrollZoom": False,
                                                    "locale": "fr", "responsive": True})


def trend(history, column, key, height=222):
    values = history.groupby("month_end")[column].mean()
    labels = [MONTHS_FR[int(date[5:7])-1] for date in values.index]
    unit = " Go" if column == "internet_gb" else " min"
    low, high = values.min(), values.max()
    pad = max((high - low) * .23, .3)
    fig = go.Figure(go.Scatter(
        x=labels, y=values, mode="lines+markers", line=dict(color=BLUE, width=3, shape="spline", smoothing=.65),
        fill="tozeroy", fillgradient=dict(type="vertical", start=max(0, low-pad), stop=high+pad,
            colorscale=[[0, "rgba(37,99,235,.015)"], [1, "rgba(37,99,235,.23)"]]),
        marker=dict(size=9, color="white", line=dict(color=BLUE, width=2.5)),
        hovertemplate="%{x} 2026<br><b>%{y:.2f}" + unit + "</b><extra></extra>"))
    fig.update_yaxes(range=[max(0, low-pad), high+pad], nticks=6, ticksuffix=unit)
    fig.update_xaxes(ticklabelstandoff=8, range=[-.10, max(len(values)-.9,.5)])
    show(fig, key, height)


def donut(labels, counts, colors, key, height=222):
    total = sum(counts)
    if not total:
        st.info("Aucune donnée pour cette sélection.")
        return
    fig = go.Figure(go.Pie(labels=labels, values=counts, domain=dict(x=[0, .5], y=[0, 1]),
                           hole=.74, marker=dict(colors=colors, line=dict(color="white", width=3)),
                           textinfo="none", showlegend=False, sort=False, direction="clockwise",
                           hovertemplate="%{label}<br>%{value:,} clients · %{percent:.1%}<extra></extra>"))
    def note(x, y, text, size, color, align="center"):
        fig.add_annotation(xref="paper", yref="paper", x=x, y=y, xanchor=align,
                           yanchor="middle", text=text, font=dict(size=size, color=color), showarrow=False)
    note(.25,.54,f"<b>{fmt(total)}</b>",21,INK)
    note(.25,.415,"clients",12,"#64748B")
    for i,(name,count,color) in enumerate(zip(labels, counts, colors)):
        y = .5 + ((len(labels)-1)/2-i)*.26
        note(.54,y, f'<span style="color:{color}">●</span>  {name}',13,INK,"left")
        note(1,y, f"<b>{pct(count/total,1)}</b>",13,INK,"right")
    show(fig, key, height, dict(l=0,r=0,t=3,b=3))


def risks(rows):
    donut(LEVELS, [int((rows.risk == x).sum()) for x in LEVELS], ["#16A36A", ORANGE, "#E74B52"], "levels")


def contracts(rows):
    counts = rows.contract.value_counts()
    fig = go.Figure(go.Bar(y=counts.index.tolist(), x=counts.tolist(), orientation="h",
                           text=[fmt(n) for n in counts], textposition="outside", cliponaxis=False,
                           marker=dict(color=[BLUE, "#6298F7", "#9EC2FF"], cornerradius=5),
                           hovertemplate="%{y}<br>%{x:,} clients<extra></extra>"))
    fig.update_layout(bargap=.53)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticklabelstandoff=8)
    fig.update_xaxes(visible=False, range=[0,counts.max()*1.27])
    show(fig, "contracts", 164)


def histogram(scores):
    counts, edges = np.histogram(scores.dropna(), bins=20, range=(0,1))
    fig = go.Figure(go.Bar(x=edges[:-1]+.025, y=counts, marker=dict(color=BLUE, cornerradius=3),
                           customdata=[f"{i*5}–{i*5+5} %" for i in range(20)],
                           hovertemplate="%{customdata}<br>%{y} clients<extra></extra>"))
    fig.update_xaxes(tickformat=".0%", range=[0,1], dtick=.2)
    show(fig, "score_dist", 175)


def gauge(score, threshold, watch):
    fig = go.Figure(go.Indicator(mode="gauge", value=score, domain=dict(x=[.05,.95], y=[.1,.98]),
                        gauge=dict(axis=dict(range=[0,1], tickvals=[0,threshold,1], tickformat=".0%"),
                                   bar=dict(color=INK,thickness=.34), borderwidth=0,
                                   steps=[dict(range=[0,watch], color="#8AD8AA"),
                                          dict(range=[watch,threshold], color="#FCD687"),
                                          dict(range=[threshold,1], color="#FFB6B6")])))
    fig.add_annotation(x=.5,y=.22,text=f"<b>{pct(score)}</b>",font_size=26,font_color=INK,showarrow=False)
    show(fig,"gauge",226,dict(l=16,r=16,t=6,b=5))


def factors(values, key):
    if not values:
        st.info("Aucune contribution disponible pour cette décision.")
        return
    ordered = sorted(values, key=lambda f:abs(f["contribution"]))
    names = [LABELS.get(v["feature"], v["feature"]) for v in ordered]
    points = [v["contribution"] * 100 for v in ordered]
    fig = go.Figure(go.Bar(x=points, y=names, orientation="h", textposition="outside",
                           text=[f"{n:+.2f}".replace(".",",") for n in points],
                           marker=dict(color=[RED if n>0 else TEAL for n in points], cornerradius=4),
                           hovertemplate="%{y}<br>%{x:+.2f} points<extra></extra>"))
    pad = max(map(abs,points),default=1) * .23
    fig.update_xaxes(range=[min(0,*points)-pad,max(0,*points)+pad],title="Points de pourcentage")
    fig.update_yaxes(ticklabelstandoff=8,showgrid=False)
    fig.add_vline(x=0,line_color="#CBD5E1",line_width=1)
    fig.update_layout(bargap=.38)
    show(fig,key,max(180,32*len(points)+52))


def curve(x, y, horizontal, vertical, key, step=False):
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line=dict(
        color=BLUE, width=2.3, shape="vh" if step else "linear"),
        fill="tozeroy", fillcolor="rgba(37,99,235,.06)",
        hovertemplate=horizontal+" · %{x:.1%}<br>"+vertical+" · %{y:.1%}<extra></extra>"))
    fig.update_xaxes(title=horizontal, tickformat=".0%", range=[0, 1])
    fig.update_yaxes(title=vertical, tickformat=".0%", range=[0, 1.02])
    show(fig, key, 265)


def confusion(values):
    counts = [[values["tn"], values["fp"]], [values["fn"], values["tp"]]]
    fig = go.Figure(go.Heatmap(
        z=counts, x=["Maintien prédit", "Départ prédit"], y=["Maintien réel", "Départ réel"],
        texttemplate="<b>%{z}</b>", textfont_size=20, colorscale=[[0, "#eff6ff"], [1, BLUE]],
        showscale=False, xgap=6, ygap=6, zmin=0,
        hovertemplate="%{y} · %{x}<br>%{z} clients<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    show(fig, "confusion", 245)


def learning(history, epoch):
    fig = go.Figure()
    for key, name, color in (("train_loss", "Entraînement", BLUE),
                             ("validation_loss", "Validation", ORANGE)):
        fig.add_scatter(x=history.epoch, y=history[key], mode="lines",
                        line=dict(width=2.5, color=color), name=name,
                        hovertemplate="Époque %{x} · %{y:.4f}<extra>"+name+"</extra>")
    fig.add_vline(x=epoch, line_dash="dot", line_color="#64748b")
    fig.update_layout(legend=dict(orientation="h", y=1.05))
    fig.update_xaxes(title="Époque")
    show(fig, "learning", 245)
