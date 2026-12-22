"""Recherche, tableau triable et dossier individuel."""

import pandas as pd
import streamlit as st

from app import charts
from app.components import badge, facts, fmt, go, header, pct, title
from app.services import CONTRACTS, LEVELS, filtered
from src.data.schema import MONTHS

COLUMNS = {
    "customer_id": "Client", "contract": "Contrat", "tenure_months": "Mois",
    "monthly_fee_mad": "Tarif (MAD)", "outstanding_mad": "Impayé (MAD)",
    "score": "Score (%)", "risk": "Risque",
}


def usage(history, key):
    if history.empty:
        st.info("Aucun relevé mensuel disponible.")
        return
    mode = st.segmented_control("Consommation", ["Internet", "Appels"], default="Internet",
                                required=True, key=key+"_mode", label_visibility="collapsed")
    charts.trend(history, "internet_gb" if mode == "Internet" else "call_minutes", key)


def render(api, clients):
    header(1, "Recherchez un client et consultez son historique mensuel.")
    with st.container(key="panel_search"):
        a, b, c, d = st.columns([1.2, 1, 1, .86], vertical_alignment="bottom")
        query = a.text_input("Rechercher un client", placeholder="Ex. C02789", key="search",
                             icon=":material/search:")
        contract = b.selectbox("Contrat", ["Tous", *CONTRACTS.values()])
        risk = c.selectbox("Risque prédit", ["Tous", *LEVELS, "Indisponible"])
        arrears = d.checkbox("Avec impayé")
        rows = filtered(clients, query, None if contract == "Tous" else contract,
                        None if risk == "Tous" else risk, arrears).reset_index(drop=True)
        if rows.empty:
            st.info("Aucun client trouvé. Modifiez l’identifiant ou les filtres.")
            return
        table = rows[list(COLUMNS)].copy()
        table["score"] = (100 * table.score).round(2)
        count = f"{fmt(len(rows))} résultat" + ("s" if len(rows) > 1 else "")
        st.caption(count + " · Cliquez sur une colonne pour trier et sur une ligne pour ouvrir le dossier.")
        event = st.dataframe(table.rename(columns=COLUMNS), hide_index=True, width="stretch",
                             height=min(len(rows) * 35 + 39, 284), on_select="rerun",
                             selection_mode="single-row", key="customers_table",
                             column_config={"Score (%)": st.column_config.ProgressColumn(
                                 "Score (%)", min_value=0, max_value=100, format="%.2f %%")})
        ids = rows.customer_id.tolist()
        if event.selection.rows and event.selection.rows[0] < len(ids):
            st.session_state.client = ids[event.selection.rows[0]]
        if st.session_state.client not in ids:
            st.session_state.client = ids[0]
    cid = st.session_state.client
    customer = api.get_customer(cid)
    if not customer:
        st.warning("Client introuvable. Actualisez le portefeuille depuis le tableau de bord.")
        return
    profile = customer["current"]
    history = pd.DataFrame(customer["history"])
    row = rows[rows.customer_id == cid].iloc[0]
    with st.container(key="panel_profile"):
        with st.container(horizontal=True, vertical_alignment="center"):
            title("Fiche client · " + cid)
            st.html(badge(row.risk + " · " + pct(row.score), {"Élevé": "red", "Modéré": "orange",
                                                           "Faible": "green"}.get(row.risk)), width="content")
            st.space("stretch")
            st.button("Analyser ce client", key="analyze", type="primary", icon=":material/query_stats:",
                      on_click=go, args=(2, cid))
        if len(history) != len(MONTHS) or pd.isna(row.score):
            st.warning("Dossier incomplet ou invalide. Un contrôle humain est nécessaire.")
        if profile:
            facts([("Ancienneté", fmt(profile["tenure_months"])+" mois"), ("Contrat", row.contract),
                   ("Abonnement", fmt(profile["monthly_fee_mad"], 2)+" MAD"),
                   ("Internet", fmt(profile["internet_gb"], 2)+" Go"),
                   ("Appels", fmt(profile["call_minutes"])+" min"),
                   ("Réclamations", fmt(profile["complaints"])),
                   ("Retard de paiement", fmt(profile["payment_delay_days"])+" j"),
                   ("Impayé actuel", fmt(profile["outstanding_mad"], 2)+" MAD"),
                   ("Incidents techniques", fmt(profile["technical_incidents"]))])
    with st.container(key="panel_monthly"):
        title("Historique mensuel", "Relevés en fin de mois")
        usage(history, "usage")
        if not history.empty:
            fields = {"month_end": "Date", "internet_gb": "Go", "call_minutes": "Minutes",
                      "monthly_fee_mad": "Tarif (MAD)", "complaints": "Réclamations",
                      "technical_incidents": "Incidents", "payment_delay_days": "Retard (j)",
                      "outstanding_mad": "Impayé (MAD)"}
            history["month_end"] = pd.to_datetime(history.month_end).dt.strftime("%d/%m/%Y")
            st.dataframe(history[list(fields)].rename(columns=fields), hide_index=True, width="stretch")
