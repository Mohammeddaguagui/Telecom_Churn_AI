"""Exécution explicite du graphe et suivi de ses événements réels."""

import streamlit as st

from app.components import badge, facts, fmt, go, header, pct, select_client, steps, title
from app.decision_details import offers, strategy
from app.services import STEPS, executed_step
from src.backend import new_request_id


def run(api, cid, request):
    progress = st.empty()
    status = {}
    labels = dict(STEPS)

    def update(node, changes):
        key, value = executed_step(node, changes)
        status[key] = value
        progress.caption(f"{labels[key]} · {value}")

    request["steps"] = status
    try:
        with st.spinner("Exécution de l’agent de rétention…"):
            request["result"] = api.recommend(cid, request_id=request["id"], on_step=update)
    finally:
        progress.empty()


def render(api, clients, info):
    header(3, "Évaluez les offres et enregistrez une décision sans contacter le client.",
           lambda: select_client(clients.customer_id.tolist(), "agent_client"))
    cid = st.session_state.client
    row = clients[clients.customer_id == cid].iloc[0]
    policy = api.offers()
    requests = st.session_state.setdefault("requests", {})
    request = requests.get(cid, {})
    result = request.get("result", {})
    with st.container(key="panel_agent_client"):
        with st.container(horizontal=True, vertical_alignment="center"):
            title("Client " + cid)
            st.html(badge(row.risk), width="content")
            st.space("stretch")
            if result.get("recorded"):
                if st.button("Nouvelle demande", icon=":material/add:", key="reset_agent"):
                    requests.pop(cid)
                    st.rerun()
                launch = False
            else:
                launch = st.button("Réessayer la demande" if request else "Lancer l'agent de rétention",
                                   type="primary", icon=":material/play_arrow:", key="run_agent")
        facts([("Risque prédit", pct(row.score)), ("Seuil du GRU", pct(info["threshold"])),
               ("Contrat", row.contract), ("Ancienneté", fmt(row.tenure_months)+" mois"),
               ("Solde impayé", fmt(row.outstanding_mad, 2)+" MAD")])
    if launch:
        # L'UUID reste identique après une erreur réseau ou un rafraîchissement.
        if not request:
            request = requests[cid] = {"id": new_request_id()}
        run(api, cid, request)
        st.rerun()
    if not request:
        try:
            checks = [rule for offer in api.eligibility(cid) for rule in offer["rules"]]
        except (LookupError, ValueError):
            st.warning("Dossier incomplet. L’agent pourra orienter le client vers un contrôle humain.")
            checks = []
        offers(policy, checks, policy["version"])
        st.caption("Aperçu des règles actuelles. Seul le lancement de l’agent enregistre une décision.")
        return
    if result.get("recorded"):
        st.success("Décision enregistrée dans PostgreSQL. Aucun envoi au client.")
    else:
        st.error(result.get("error", "Exécution interrompue. Enregistrement non confirmé."))
    if request.get("steps"):
        with st.container(key="panel_steps"):
            title("Parcours de l’agent", "Étapes observées dans LangGraph")
            steps(request["steps"])
    elif result.get("recorded"):
        st.info("Décision relue depuis le journal, sans réexécution du graphe.")
    if result.get("action"):
        offers(policy, result["evaluated_rules"], result["policy_version"])
        strategy(result, policy)
    if result.get("recorded"):
        st.button("Consulter l’historique des décisions", key="journal", on_click=go,
                  args=(4,), icon=":material/history:")
