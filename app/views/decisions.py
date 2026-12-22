"""Journal PostgreSQL, filtrage en heure marocaine et export de la sélection."""

import pandas as pd
import streamlit as st

from app import charts
from app.components import facts, fmt, header, title
from app.decision_details import offer_names, offers, strategy
from app.services import ACTIONS, journal


def local_time(record):
    return pd.Timestamp(record["recorded_at"]).tz_convert("Africa/Casablanca")


def summary(record, policy):
    offer = record["offer_id"]
    return {"Client": record["customer_id"], "Date et heure": local_time(record).strftime("%d/%m/%Y %H:%M:%S"),
            "Score (%)": None if record["score"] is None else round(100*record["score"], 2),
            "Action": ACTIONS[record["action"]], "Offre": offer_names(policy, record).get(offer, offer) or "Aucune",
            "Statut": "Enregistrée", "Identifiant de décision": record["request_id"]}


def render(api):
    header(4, "Décisions enregistrées dans PostgreSQL · Heure de Casablanca")
    rows = journal(api)
    if not rows:
        with st.container(key="panel_empty"):
            title("Aucune décision enregistrée", "Lancez l’agent de rétention pour créer une première décision.")
        return
    policy = api.offers()
    with st.container(key="panel_journal"):
        a, b, c, d = st.columns([1, 1, 1, 1.2])
        query = a.text_input("Client", placeholder="Identifiant", key="log_client", icon=":material/search:")
        start = b.date_input("Du", value=local_time(rows[-1]).date(), format="DD/MM/YYYY", key="start")
        end = c.date_input("Au", value=local_time(rows[0]).date(), format="DD/MM/YYYY", key="end")
        action = d.selectbox("Action", ["Toutes", *ACTIONS.values()], key="action")
        if start and end and start > end:
            st.warning("La date de fin doit être postérieure ou égale à la date de début.")
            return
        rows = [r for r in rows if query.strip().upper() in r["customer_id"]
                and (not start or local_time(r).date() >= start)
                and (not end or local_time(r).date() <= end)
                and (action == "Toutes" or ACTIONS[r["action"]] == action)]
        if not rows:
            st.info("Aucune décision pour cette sélection.")
            return
        frame = pd.DataFrame([summary(r, policy) for r in rows])
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            title(f"{fmt(len(rows))} décision" + ("s" if len(rows) > 1 else ""),
                  "Sélectionnez une ligne pour consulter le détail.")
            st.download_button("Exporter en CSV", frame.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                               "decisions.csv", "text/csv", icon=":material/download:", on_click="ignore")
        event = st.dataframe(frame, width="stretch", hide_index=True, height=min(35*len(rows)+40, 325),
                             on_select="rerun", selection_mode="single-row", key="journal_table")
    selected = next(iter(event.selection.rows), 0)
    decision = rows[selected if selected < len(rows) else 0]
    with st.container(key="panel_record"):
        title("Détail de la décision", decision["request_id"])
        facts([("Horodatage", local_time(decision).strftime("%d/%m/%Y à %H:%M:%S")),
               ("Date de référence", pd.Timestamp(decision["reference_date"]).strftime("%d/%m/%Y")),
               ("Version du GRU", decision["model_version"]), ("Politique", decision["policy_version"])])
    strategy(decision, policy)
    offers(policy, decision["evaluated_rules"], decision["policy_version"])
    if decision["factors"]:
        with st.container(key="panel_historical_shap"):
            title("Contributions SHAP enregistrées", "Points de pourcentage au moment de la décision")
            charts.factors(decision["factors"], "saved_shap")
