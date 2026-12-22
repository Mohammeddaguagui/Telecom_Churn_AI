"""Données de l'application. Aucun calcul d'entraînement et aucune décision en cache partagé."""

import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.metrics import precision_recall_curve, roc_curve

from src.backend import open_backend
from src.models.gru import DATA, MODEL_DIR, ROOT

# La coupure à 10 % est descriptive. Seul le seuil de validation déclenche l'agent.
WATCH = 0.10
LEVELS = ["Faible", "Modéré", "Élevé"]
CONTRACTS = {"monthly": "Mensuel", "annual": "Annuel", "two_year": "Deux ans"}
ACTIONS = {"monitor": "Suivi simple", "human_review": "Intervention humaine",
           "recommend_offer": "Proposition d’offre", "customer_not_found": "Client absent"}
STEPS = [
    ("lookup", "Récupération de l’historique"), ("validate", "Validation des données"),
    ("predict", "Prédiction GRU"), ("explain", "Explication SHAP"),
    ("eligibility", "Vérification de l’éligibilité"), ("action", "Sélection de l’action"),
    ("journal", "Enregistrement de la décision"),
]


def stamp():
    paths = [MODEL_DIR / name for name in ("model.pt", "config.json", "metadata.json", "preprocessor.joblib")]
    paths += [ROOT / "config/offers.json", ROOT / ".env", DATA / "train.npz", DATA / "preprocessor.joblib"]
    return tuple(p.stat().st_mtime_ns if p.exists() else None for p in paths)


@st.cache_resource(show_spinner=False)
def backend(version):
    return open_backend()


def level(score, threshold):
    if pd.isna(score):
        return "Indisponible"
    if score >= threshold:
        return LEVELS[2]
    return LEVELS[1] if score >= WATCH else LEVELS[0]


@st.cache_data(ttl=300, max_entries=3, show_spinner=False)
def portfolio(_api, version, model_version, threshold):
    clients, history = _api.portfolio()
    clients["risk"] = clients["score"].map(lambda value: level(value, threshold))
    clients["contract"] = clients.contract_type.map(CONTRACTS).fillna("Inconnu")
    return clients, history


def filtered(frame, query="", contract=None, risk=None, arrears=False):
    rows = frame[frame.customer_id.str.contains(query.strip().upper(), regex=False)]
    if contract:
        rows = rows[rows.contract == contract]
    if risk:
        rows = rows[rows.risk == risk]
    if arrears:
        rows = rows[rows.outstanding_mad > 0]
    return rows


def journal(api):
    rows = []
    while True:
        page = api.decisions(limit=500, offset=len(rows))
        rows.extend(page)
        if len(page) < 500:
            return rows


def executed_step(node, update):
    if node == "absent":
        return "lookup", "Client absent"
    if node in ("select_offer", "review", "low_risk"):
        return "action", "Terminée"
    if node == "journal":
        return node, "Terminée" if update["result"].get("recorded") else "Non confirmée"
    if update.get("route") == "journal":
        return node, "Interrompue"
    return node, "Terminée"


def test_curves(metrics):
    """Reconstruire les courbes uniquement si les scores sont ceux du rapport publié."""
    scores = DATA / "test_scores.csv"
    if not scores.is_file() or hashlib.sha256(scores.read_bytes()).hexdigest() != metrics["scores_sha256"]:
        return None
    from src.evaluation.evaluate import compare

    if not all((DATA / f"{name}.npz").exists() for name in ["train", "validation", "test"]):
        return None
    values, measured = compare(DATA, metrics)
    if any(measured[k] != metrics[k] for k in ("confusion", "customers", "departures", "pr_auc_ap", "roc_auc")):
        return None
    fpr, tpr, _ = roc_curve(values.churn, values.score)
    precision, recall, _ = precision_recall_curve(values.churn, values.score)
    return fpr, tpr, recall[::-1], precision[::-1]
