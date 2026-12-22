"""Composants communs et navigation en français."""

from base64 import b64encode
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from app.services import LEVELS, STEPS

PAGES = [
    ("Tableau de bord", "dashboard"),
    ("Portefeuille clients", "group"),
    ("Analyse prédictive", "query_stats"),
    ("Agent de rétention", "neurology"),
    ("Historique des décisions", "history"),
    ("Performances IA", "monitoring"),
]
SUBTITLE = "Plateforme intelligente de prédiction et de rétention client."

ICONS = {
    "people": '<circle cx="9" cy="8" r="3.5"/><path d="M2 21v-2a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v2M16 5a3.5 3.5 0 0 1 0 7M18 15q4 1 4 6"/>',
    "risk": '<path d="M10.2 4a2.1 2.1 0 0 1 3.6 0l8 14a2 2 0 0 1-1.8 3H4a2 2 0 0 1-1.8-3zM12 9v4m0 4h.01"/>',
    "score": '<path d="M4 19a10 10 0 1 1 16 0ZM12 15l5-6"/><circle cx="12" cy="15" r="1.2"/>',
    "check": '<rect x="4" y="4" width="16" height="18" rx="3"/><rect x="8" y="2" width="8" height="5" rx="1" fill="white"/><path d="m8 14 3 3 5-6"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18"/>',
    "curve": '<path d="M3 3v18h18M6 16l5-6 3 3 7-8"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
}


def symbol(svg, size):
    encoded = b64encode(svg.encode()).decode()
    return f'<img width="{size}" height="{size}" alt="" src="data:image/svg+xml;base64,{encoded}">'


def icon(name, color="blue"):
    stroke = {"blue": "#2563EB", "green": "#16A34A", "red": "#DC2626", "orange": "#D97706"}[color]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{stroke}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    return symbol(svg, 22)


def fmt(value, digits=0):
    return "—" if pd.isna(value) else f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def pct(value, digits=2):
    return "—" if pd.isna(value) else fmt(100 * value, digits) + " %"


def badge(text, color=None):
    color = color or {"Faible": "green", "Modéré": "orange", "Élevé": "red"}.get(text, "gray")
    return f'<span class="pill {color}"><i></i>{escape(text)}</span>'


def go(page, customer=None):
    if customer is not None:
        st.session_state.client = customer
    st.session_state.view = page


def sidebar(db_ok, model_ok):
    with st.sidebar:
        logo = symbol('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44">
        <rect width="44" height="44" rx="12" fill="#2563eb"/>
        <path d="M9 23h4l4-10 6 19 5-16 3 7h5" stroke="white" stroke-width="3"
          stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>''', 42)
        st.html(f'''<div class="identity">{logo}
        <div>Telecom<br>Retention <span>AI</span></div></div>''')
        st.html('<div class="nav-label">Navigation</div>')
        for number, (label, glyph) in enumerate(PAGES):
            active = st.session_state.view == number
            st.button(label, key=f"nav_{number}", type="primary" if active else "secondary",
                      icon=f":material/{glyph}:", on_click=go, args=(number,), width="stretch")
        with st.container(key="foot"):
            states = ""
            for label, ready in (("PostgreSQL", db_ok), ("Modèle GRU", model_ok)):
                text = "En ligne" if ready else "Indisponible"
                states += f'<div class="service">{label}<span class="{"live" if ready else "down"}"><i></i>{text}</span></div>'
            st.html(f'''<div class="statusbox">{states}</div>
                <div class="credits">Projet académique IA<br><b>Mohammed DAGUAGUI<br>Saad ESSAYAFI</b></div>''')


def header(page, subtitle, controls=None):
    title = f'<div class="page-title"><h1>{PAGES[page][0]}</h1><p>{escape(subtitle)}</p></div>'
    if controls:
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.html(title, width="content")
            controls()
    else:
        st.html(title)


def cards(items):
    html = ""
    for name, value, detail, glyph, color in items:
        html += f'''<div class="kpi"><div class="ki {color}">{icon(glyph, color)}</div>
           <div class="k-label">{escape(name)}</div><strong>{escape(value)}</strong>
           <div class="k-description">{escape(detail)}</div></div>'''
    st.html(f'<div class="kpis">{html}</div>')


def title(label, note=""):
    st.html(f'<div class="section-title">{escape(label)}</div>' +
            (f'<div class="subnote">{escape(note)}</div>' if note else ""), width="content")


def facts(items):
    st.html('<div class="facts">' + "".join(
        f'<div>{escape(k)}<b>{escape(str(v))}</b></div>' for k, v in items) + '</div>')


def select_client(ids, key):
    chosen = st.session_state.client
    if chosen not in ids:
        chosen = ids[0]
    if st.session_state.get(key) not in (None, chosen) and st.session_state.get("last_page") != st.session_state.view:
        st.session_state[key] = chosen
    value = st.selectbox("Identifiant client", ids, index=ids.index(chosen), key=key,
                         icon=":material/person_search:", width=230, label_visibility="collapsed")
    st.session_state.client = value
    return value


def steps(status):
    html = ""
    for key, name in STEPS:
        text = status.get(key, "Ignorée")
        color = {"Terminée": "green", "Ignorée": "gray"}.get(text, "orange")
        html += f'<div class="step"><span>{name}</span>{badge(text, color)}</div>'
    st.html(html)


def style():
    st.html(Path(__file__).with_name("style.css"))
