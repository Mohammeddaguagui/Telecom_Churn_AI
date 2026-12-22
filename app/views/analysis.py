"""Prédiction et interprétation locales, uniquement pour le client sélectionné."""

import pandas as pd
import streamlit as st

from app import charts
from app.components import badge, facts, fmt, go, header, pct, select_client, title
from app.services import WATCH, level, stamp
from app.views.customers import usage
from src.explainability.explain import LABELS


def explain_text(explanation):
    st.markdown(f"Le score de référence SHAP est de **{pct(explanation['base_value'])}**. "
                f"En ajoutant les contributions des six mois, on atteint **{pct(explanation['score'])}**.")
    for factor in explanation["factors"][:3]:
        value = factor["contribution"]
        if value:
            verb = "augmente" if value > 0 else "réduit"
            st.markdown(f"**{LABELS[factor['feature']]}** · Cette variable {verb} le score de "
                        f"**{fmt(abs(value)*100, 2)} points**.")
    st.caption("SHAP décrit l’influence des variables sur cette prédiction. Une contribution ne prouve pas la cause d’un départ.")


def render(api, clients, info):
    header(2, "Estimation du risque de résiliation en juillet 2026.",
           lambda: select_client(clients.customer_id.tolist(), "analysis_client"))
    cid = st.session_state.client
    history = pd.DataFrame(api.get_history(cid))
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        title("Client " + cid, "Analyse des six derniers relevés mensuels")
        launch = st.button("Lancer la prédiction", key="predict", type="primary", icon=":material/play_arrow:")
    # Un changement de client, d'historique ou de modèle invalide l'explication en session.
    signature = (cid, stamp(), history.to_json())
    if launch or st.session_state.get("prediction_key") != signature:
        try:
            with st.spinner("Prédiction GRU et calcul des contributions SHAP du client…"):
                prediction = api.predict(cid)
                explanation = api.explain(cid)
                if abs(explanation["score"] - prediction["score"]) > 1e-6:
                    raise ValueError("Score et explication incohérents.")
        except (LookupError, ValueError):
            st.warning("Historique incomplet ou explication non vérifiable. Contrôle humain requis.")
            st.button("Ouvrir l’agent de rétention", on_click=go, args=(3, cid))
            return
        st.session_state.prediction = prediction
        st.session_state.explanation = explanation
        st.session_state.prediction_key = signature
    prediction = st.session_state.prediction
    explanation = st.session_state.explanation
    score = prediction["score"]
    threshold = prediction["threshold"]
    left, right = st.columns([1, 1.4])
    with left.container(key="panel_gauge"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            title("Risque de résiliation")
            st.html(badge(level(score, threshold)), width="content")
        charts.gauge(score, threshold, WATCH)
        st.caption(f"Modéré dès {pct(WATCH, 0)} · Élevé dès {pct(threshold)}")
    with right.container(key="panel_individual"):
        title("Évolution des usages")
        usage(history, "individual")
    with st.container(key="panel_shap"):
        title("Pourquoi ce client présente-t-il ce niveau de risque ?",
              "Contributions SHAP · En rouge, hausse du score. En vert, baisse du score.")
        graph, text = st.columns([1.55, 1], vertical_alignment="center")
        with graph:
            charts.factors(explanation["factors"], "shap")
        with text:
            explain_text(explanation)
        facts([("Version du GRU", prediction["model_version"]),
               ("Date de référence", pd.Timestamp(prediction["reference_date"]).strftime("%d/%m/%Y")),
               ("Seuil de décision", pct(threshold))])
        st.button("Obtenir une stratégie de rétention", type="primary", key="strategy",
                  icon=":material/neurology:", on_click=go, args=(3, cid))
