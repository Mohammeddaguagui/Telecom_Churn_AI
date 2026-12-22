"""Vue du portefeuille et accès aux dossiers prioritaires."""

import streamlit as st

from app import charts
from app.components import SUBTITLE, badge, cards, fmt, go, header, icon, pct, title
from app.services import CONTRACTS, WATCH, filtered, portfolio


def render(api, clients, history, info):
    def controls():
        with st.container(horizontal=True, width="content", vertical_alignment="center"):
            st.html(f'<div class="period">{icon("calendar")} Janv. – Juin 2026</div>', width="content")
            with st.popover("Filtres", icon=":material/tune:"):
                st.selectbox("Type de contrat", ["Tous", *CONTRACTS.values()], key="dash_contract")
                st.checkbox("Avec impayé en juin", key="dash_arrears")
                if st.button("Actualiser les données", icon=":material/refresh:"):
                    portfolio.clear()
                    st.rerun()
    header(0, SUBTITLE, controls)
    contract = st.session_state.dash_contract
    rows = filtered(clients, contract=None if contract=="Tous" else contract,
                    arrears=st.session_state.dash_arrears)
    if len(rows) != len(clients):
        st.caption(f"Sélection de {fmt(len(rows))} clients · Contrat — {contract}" +
                   (" · Impayé en juin" if st.session_state.dash_arrears else ""))
    if rows.empty:
        st.info("Aucun client pour ces filtres. Modifiez la sélection dans Filtres.")
        return
    selected = history[history.customer_id.isin(rows.customer_id)]
    counts = api.recommendation_counts()
    offers = rows.customer_id.map(counts).fillna(0)
    total = int(rows.score.count())
    high = int(rows.score.ge(info["threshold"]).sum())
    cards([
        ("Total clients", fmt(len(rows)), f"{fmt(len(selected))} relevés mensuels", "people", "blue"),
        ("Risque élevé", fmt(high), f"{pct(high/total,1) if total else '—'} des clients évalués", "risk", "red"),
        ("Risque moyen", pct(rows.score.mean()), "Résiliation prédite en juillet", "score", "orange"),
        ("Recommandations", fmt(offers.sum()), f"{fmt((offers > 0).sum())} clients concernés", "check", "green"),
    ])
    if total != len(rows):
        st.warning(f"{len(rows)-total} dossiers incomplets ou invalides exclus du calcul des risques.")
    left, right = st.columns([1.37,1])
    with left.container(key="panel_trend"):
        with st.container(horizontal=True,horizontal_alignment="distribute",vertical_alignment="center"):
            title("Consommation mensuelle")
            mode = st.segmented_control("Usage", ["Internet","Appels"], default="Internet",
                                        required=True, key="trend_type",label_visibility="collapsed")
        if selected.empty:
            st.info("Aucun relevé disponible pour cette sélection.")
        else:
            charts.trend(selected, "internet_gb" if mode=="Internet" else "call_minutes", "monthly", 229)
    with right.container(key="panel_risk"):
        with st.container(horizontal=True,horizontal_alignment="distribute",vertical_alignment="center"):
            title("Niveaux de risque")
            st.button("",key="risk_help",icon=":material/info:",type="tertiary",disabled=True,
                      help=f"Faible sous {pct(WATCH,0)}, modéré jusqu’au seuil. Élevé à partir de {pct(info['threshold'])}.")
        charts.risks(rows)
    left, right = st.columns([1.37,1])
    with left.container(key="panel_top"):
        with st.container(horizontal=True,horizontal_alignment="distribute",vertical_alignment="center"):
            title("Top 10 des clients à risque")
            st.button("Voir tout", key="to_list",type="tertiary", icon=":material/arrow_forward:",
                      icon_position="right",on_click=go,args=(1,))
        widths = [1.3,1.15,1,1,.45]
        for cell, label in zip(st.columns(widths), ["Client","Contrat","Score","Risque",""]):
            cell.html(f'<div class="top-head">{label}</div>')
        for row in rows.dropna(subset=["score"]).nlargest(10,"score").itertuples():
            key = row.customer_id
            a,b,c,d,e = st.columns(widths,vertical_alignment="center")
            a.button(key, key="rank_"+key,type="tertiary", on_click=go,args=(2,key))
            b.html(f'<span class="mini">{row.contract}</span>')
            c.html(f'<span class="rank">{pct(row.score)}</span>')
            d.html(badge(row.risk))
            e.button("", icon=":material/chevron_right:", type="tertiary", key="open_"+key,
                     help="Analyser "+key, on_click=go,args=(2,key))
    with right:
        with st.container(key="panel_contracts"):
            title("Répartition par contrat")
            charts.contracts(rows)
        with st.container(key="panel_scores"):
            title("Distribution des scores", "Nombre de clients par tranche de risque prédit")
            charts.histogram(rows.score)
    st.caption("Données synthétiques · Moyennes mensuelles par client · Le risque estimé pour juillet ne préjuge pas d’un départ.")
