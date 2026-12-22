"""Rendu commun à l'agent et au journal, à partir des faits enregistrés."""

from html import escape

import streamlit as st

from app.components import badge, facts, fmt, pct, title
from app.services import ACTIONS
from src.explainability.explain import LABELS, points


def offer_names(policy, decision):
    """Ne pas appliquer un nouveau libellé à une décision d'une politique antérieure."""
    if decision["policy_version"] != policy["version"]:
        return {}
    return {offer["offer_id"]: offer["label"] for offer in policy["offers"]}


def observed(rule):
    value = rule["observed"]
    if value is None:
        return "Donnée absente ou incorrecte"
    if rule["field"] == "recent_promotion":
        return "Promotion récente" if value else "Aucune promotion récente"
    if rule["field"] == "outstanding_mad":
        return fmt(value, 2) + " MAD"
    return fmt(value) + (" mois" if rule["field"] == "tenure_months" else " incident(s)")


def offers(policy, rules, version):
    title("Offres commerciales", "Toutes les conditions d’une offre doivent être remplies.")
    if not rules:
        st.info("Éligibilité non vérifiée pour ce dossier. Aucune offre autorisée.")
        return
    labels = offer_names(policy, {"policy_version": version})
    groups = {}
    for rule in rules:
        groups.setdefault(rule["offer_id"], []).append(rule)
    columns = st.columns(2)
    for i, (key, checks) in enumerate(groups.items()):
        with columns[i % 2].container(key="panel_offer_"+key):
            valid = all(item["status"] == "passed" for item in checks)
            st.html(badge("Éligible", "green") if valid else badge("Non éligible", "red"))
            title(labels.get(key, key))
            for rule in checks:
                name, color = {"passed": ("Validée", "green"), "failed": ("Refusée", "red"),
                               "unknown": ("Inconnue", "orange")}[rule["status"]]
                st.html(f'<div class="rule">{badge(name, color)} &nbsp;{escape(rule["label"])}'
                        f'<br><b>Valeur observée</b>{escape(observed(rule))}</div>')


def strategy(decision, policy):
    with st.container(key="panel_strategy"):
        title("Stratégie de rétention recommandée")
        action = decision["action"]
        offer = decision["offer_id"]
        label = offer_names(policy, decision).get(offer, offer)
        st.html(badge(ACTIONS[action], "orange" if action == "human_review" else "blue"))
        facts([("Client", decision["customer_id"]), ("Risque prédit", pct(decision["score"])),
               ("Offre retenue", label or "Aucune"), ("Seuil du GRU", pct(decision["threshold"]))])
        st.write(decision["justification"])
        factors = decision["factors"]
        if factors:
            top = [f"{LABELS[f['feature']]} ({points(f['contribution'])} points)" for f in factors[:3]]
            st.caption("Principales contributions SHAP · " + " · ".join(top))
        checks = decision["evaluated_rules"]
        if checks:
            passed = sum(item["status"] == "passed" for item in checks)
            st.caption(f"{passed} condition(s) validée(s) sur {len(checks)} vérifiées · "
                       f"Politique {decision['policy_version']} · Modèle {decision['model_version']}")
