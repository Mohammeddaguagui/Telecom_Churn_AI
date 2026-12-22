"""Graphe de recommandation locale. Aucun nœud ne contacte un client."""

from typing import TypedDict

import pandas as pd
import psycopg
from langgraph.graph import END, START, StateGraph

from src.business.policy import evaluate_offer, refusal_reasons
from src.data.schema import MONTHS, validate_history
from src.database.repository import HistoryChanged
from src.explainability.explain import LABELS


class State(TypedDict, total=False):
    customer_id: str
    request_id: str | None
    customer: dict | None
    history: pd.DataFrame
    decision: dict
    offers: list
    route: str
    result: dict


def build_graph(repository, risk, policy, *, observer=None):
    def tool(name, function, *args):
        if observer is None:
            return function(*args)
        return observer.tool(name, function, *args)

    def lookup(state):
        key = state["customer_id"]
        decision = {
            "customer_id": key, "request_id": state.get("request_id"), "reference_date": MONTHS[-1],
            "recorded_at": None, "model_version": risk.version, "policy_version": policy["version"],
            "threshold": risk.threshold, "score": None, "base_value": None, "factors": [],
            "evaluated_rules": [], "offer_id": None,
        }
        return {"customer": tool("customer", repository.customer, key), "decision": decision}

    def absent(state):
        return {"decision": {**state["decision"], "action": "customer_not_found",
                             "reason": "missing_customer",
                             "justification": "Client introuvable. Aucune offre proposée."}}

    def validate(state):
        history = pd.DataFrame(state["customer"]["history"])
        try:
            tool("validate_history", validate_history, history)
            if set(history["customer_id"]) != {state["customer_id"]}:
                raise ValueError("Historique attribué à un autre client.")
        except ValueError as exc:
            return {"route": "journal", "decision": {
                **state["decision"], "action": "human_review", "reason": "invalid_history",
                "justification": f"Contrôle humain requis. {exc} Aucune offre proposée."}}
        return {"route": "predict", "history": history}

    def predict(state):
        prediction = tool("gru", risk.predict, state["history"])
        return {"decision": {**state["decision"], "score": prediction["score"]}}

    def explain(state):
        decision = state["decision"]
        try:
            explanation = tool("shap", risk.explain, state["history"])
            if abs(explanation["score"] - decision["score"]) > 1e-6:
                raise ValueError("Écart entre GRU et SHAP.")
        except ValueError:
            return {"route": "journal", "decision": {
                **decision, "action": "human_review", "reason": "invalid_explanation",
                "justification": "Explication non vérifiée. Contrôle humain requis sans offre."}}
        return {"route": "eligibility", "decision": {
            **decision, "base_value": explanation["base_value"], "factors": explanation["factors"]}}

    def eligibility(state):
        current = state["customer"]["current"] or {}
        offers = [tool(offer["offer_id"], evaluate_offer, offer, current)
                  for offer in policy["offers"]]
        rules = [rule for offer in offers for rule in offer["rules"]]
        decision = {**state["decision"], "evaluated_rules": rules}
        if decision["score"] < risk.threshold:
            route = "low_risk"
        elif any(offer["eligible"] for offer in offers):
            route = "select_offer"
        else:
            route = "review"
        return {"offers": offers, "decision": decision, "route": route}

    def low_risk(state):
        decision = state["decision"]
        score = f"{decision['score']:.2%}".replace(".", ",")
        threshold = f"{risk.threshold:.2%}".replace(".", ",")
        message = f"Score {score} inférieur au seuil {threshold}. Suivi sans offre."
        return {"decision": {**decision, "action": "monitor", "reason": "low_risk",
                             "justification": message}}

    def select_offer(state):
        decision = state["decision"]
        offer = next(item for item in state["offers"] if item["eligible"])
        main = decision["factors"][0]
        impact = f"{100 * main['contribution']:+.2f}".replace(".", ",")
        detail = f"{LABELS[main['feature']]} ({impact} points)"
        current = state["customer"]["current"]
        if offer["offer_id"] == "discount":
            evidence = f"{current['tenure_months']} mois d'ancienneté, sans impayé ni promotion récente"
        else:
            evidence = f"{current['technical_incidents']} incidents le dernier mois"
        message = f"Proposition de {offer['label'].lower()} ({evidence}). Facteur principal du score — {detail}."
        if offer["offer_id"] != "discount":
            discount = next((o for o in state["offers"] if o["offer_id"] == "discount"), None)
            if discount and not discount["eligible"]:
                message += " Remise refusée pour " + refusal_reasons(discount["rules"]) + "."
        return {"decision": {**decision, "action": "recommend_offer", "reason": "eligible",
                             "offer_id": offer["offer_id"], "justification": message}}

    def review(state):
        rules = state["decision"]["evaluated_rules"]
        return {"decision": {
            **state["decision"], "action": "human_review", "reason": "no_eligible_offer",
            "justification": "Contrôle humain requis. Offres refusées pour " + refusal_reasons(rules) + "."}}

    def journal(state):
        decision = state["decision"]
        if decision["request_id"] is None:
            return {"result": {**decision, "recorded": False, "preview": True}}
        try:
            history = state["customer"]["history"] if state["customer"] else []
            saved = tool("record", repository.record, decision, history)
        except HistoryChanged:
            return {"result": {"customer_id": state["customer_id"], "request_id": decision["request_id"],
                               "recorded": False, "preview": False, "action": None, "offer_id": None,
                               "error": "Historique modifié. Actualiser le dossier et recalculer."}}
        except psycopg.Error:
            return {"result": {**decision, "recorded": False, "preview": False,
                               "error": "Écriture PostgreSQL non confirmée. Réessayer avec la même demande."}}
        return {"result": {**saved, "recorded": True, "preview": False}}

    graph = StateGraph(State)
    for node in (lookup, absent, validate, predict, explain, eligibility, low_risk, select_offer,
                 review, journal):
        graph.add_node(node.__name__, observer.wrap(node) if observer is not None else node)
    graph.add_edge(START, "lookup")
    graph.add_conditional_edges("lookup", lambda s: "absent" if s["customer"] is None else "validate",
                                ["absent", "validate"])
    graph.add_conditional_edges("validate", lambda s: s["route"], ["predict", "journal"])
    graph.add_edge("predict", "explain")
    graph.add_conditional_edges("explain", lambda s: s["route"], ["eligibility", "journal"])
    graph.add_conditional_edges("eligibility", lambda s: s["route"],
                                ["low_risk", "select_offer", "review"])
    for node in ("absent", "low_risk", "select_offer", "review"):
        graph.add_edge(node, "journal")
    graph.add_edge("journal", END)
    return graph.compile()
