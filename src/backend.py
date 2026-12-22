"""Point d'entrée Python pour Streamlit. Aucun affichage ni lancement de commande."""

import json
import re
from copy import deepcopy
from functools import lru_cache
from uuid import UUID, uuid4

import pandas as pd
import psycopg

from src.agent.graph import build_graph
from src.agent.risk import RiskService
from src.business.policy import evaluate_offers, load_policy
from src.data.schema import MONTHS, validate_history
from src.database.local import start_database
from src.database.repository import Repository
from src.database.setup import prepare_database
from src.models.gru import DATA, MODEL_DIR, REPORTS


def normalize_id(customer_id):
    key = customer_id.strip().upper()
    if not re.fullmatch(r"C[0-9]{5}", key):
        raise ValueError("Identifiant attendu sous la forme C00001.")
    return key


def new_request_id():
    """Créer une seule fois par demande explicite, puis conserver en session."""
    return str(uuid4())


@lru_cache(maxsize=1)
def model_service(model_stamp=None):
    return RiskService()


def model_performance():
    """Résultats du test réservé et courbes disponibles même sans PostgreSQL."""
    metrics = json.loads((REPORTS / "metrics_gru.json").read_text(encoding="utf-8"))
    selection = json.loads((REPORTS / "selection_gru.json").read_text(encoding="utf-8"))
    if metrics["model_version"] != selection["model_version"]:
        raise ValueError("Résultats et sélection de versions différentes.")
    return {
        "metrics": metrics, "selection": selection,
        "training_history": pd.read_csv(REPORTS / "entrainement_gru.csv").to_dict("records"),
        "figures": {name: str(REPORTS / "figures" / f"{name}_gru.png")
                    for name in ("entrainement", "evaluation")},
    }


class Backend:
    def __init__(self, repository, risk, policy, *, observer=None):
        self._repository = repository
        self._risk = risk
        self._policy = policy
        self._graph = build_graph(repository, risk, policy, observer=observer)

    def dashboard(self):
        return {**self._repository.dashboard(), "reference_date": MONTHS[-1],
                "model_version": self._risk.version, "threshold": self._risk.threshold,
                "policy_version": self._policy["version"]}

    def search_customers(self, query="", limit=50, offset=0, contract=None):
        return self._repository.search(query, limit, offset, contract)

    def get_customer(self, customer_id):
        return self._repository.customer(normalize_id(customer_id))

    def portfolio(self):
        rows = pd.DataFrame(self._repository.portfolio_rows())
        if rows.empty:
            raise LookupError("Portefeuille vide.")
        clients = rows[["customer_id"]].drop_duplicates()
        history = rows.dropna(subset=["month_end"])
        scores = self._risk.predict_many(history)
        current = clients.merge(history[history.month_end == MONTHS[-1]], how="left", on="customer_id")
        current["score"] = current["customer_id"].map(scores).astype(float)
        return current, history[["customer_id", "month_end", "internet_gb", "call_minutes"]]

    def recommendation_counts(self):
        return self._repository.recommendation_counts()

    def model_info(self):
        model = self._risk.explainer.model
        return {"version": self._risk.version, "threshold": self._risk.threshold,
                "layers": model.gru.num_layers, "months": model.months,
                "hidden_size": model.gru.hidden_size, "input_size": model.gru.input_size}

    def get_history(self, customer_id):
        customer = self.get_customer(customer_id)
        if customer is None:
            raise LookupError("Client introuvable.")
        return customer["history"]

    def predict(self, customer_id):
        return self._risk.predict(pd.DataFrame(self.get_history(customer_id)))

    def explain(self, customer_id):
        return self._risk.explain(pd.DataFrame(self.get_history(customer_id)))

    def offers(self):
        return deepcopy(self._policy)

    def eligibility(self, customer_id):
        rows = self.get_history(customer_id)
        validate_history(pd.DataFrame(rows))
        return evaluate_offers(self._policy, rows[-1])

    def recommend(self, customer_id, *, request_id=None, on_step=None):
        """Sans UUID, aperçu uniquement. Avec UUID, journalisation idempotente."""
        key = normalize_id(customer_id)
        token = str(UUID(str(request_id))) if request_id is not None else None
        try:
            if token:
                previous = self._repository.decision(token)
                if previous is not None:
                    if previous["customer_id"] != key:
                        raise ValueError("Cette demande appartient à un autre client.")
                    return {**previous, "recorded": True, "preview": False}
            inputs = {"customer_id": key, "request_id": token}
            if on_step is None:
                return self._graph.invoke(inputs)["result"]
            # Les événements viennent des nœuds du graphe, y compris les sorties anticipées.
            for event in self._graph.stream(inputs, stream_mode="updates"):
                for node, update in event.items():
                    on_step(node, update)
                    if node == "journal":
                        result = update["result"]
            return result
        except psycopg.Error:
            return {"customer_id": key, "request_id": token, "recorded": False,
                    "preview": token is None, "action": None, "offer_id": None,
                    "error": "Lecture PostgreSQL impossible. Aucune décision confirmée."}

    def decisions(self, customer_id=None, limit=50, offset=0, action=None):
        key = normalize_id(customer_id) if customer_id is not None else None
        return self._repository.decisions(key, limit, offset, action)

    def get_decision(self, request_id):
        return self._repository.decision(request_id)

    def performance(self):
        result = model_performance()
        result["matches_loaded_model"] = result["metrics"]["model_version"] == self._risk.version
        return result


def current_model():
    files = [MODEL_DIR / name for name in ("model.pt", "config.json", "preprocessor.joblib", "metadata.json")]
    files += [DATA / "train.npz", DATA / "preprocessor.joblib"]
    return model_service(tuple(path.stat().st_mtime_ns for path in files))


def open_backend():
    """À mettre en cache comme ressource. Aucune connexion n'est partagée entre requêtes."""
    policy = load_policy()
    params = start_database()
    prepare_database(params, policy)
    return Backend(Repository(params), current_model(), policy)
