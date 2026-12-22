"""Réutiliser le modèle et la référence SHAP entre les appels de l'application."""

import json
from threading import Lock

import torch

from src.data.prepare import make_sequences
from src.data.schema import MONTHS, validate_history
from src.explainability.shap_gru import GRUExplainer
from src.models.gru import MODEL_DIR, predict_proba

# SHAP 0.54 utilise temporairement le générateur NumPy global.
_shap_lock = Lock()


class RiskService:
    def __init__(self):
        torch.set_num_threads(1)
        self.explainer = GRUExplainer()
        self.version = self.explainer.version
        config = json.loads((MODEL_DIR / "config.json").read_text(encoding="utf-8"))
        self.threshold = config["threshold"]
        if not 0 <= self.threshold <= 1:
            raise ValueError("Seuil GRU incorrect.")

    def predict(self, history):
        validate_history(history)
        x, ids = make_sequences(history, self.explainer.preprocessor)
        if len(ids) != 1:
            raise ValueError("Un seul client est attendu.")
        score = float(predict_proba(self.explainer.model, x)[0])
        return {"customer_id": str(ids[0]), "reference_date": MONTHS[-1],
                "model_version": self.version, "score": score, "threshold": self.threshold,
                "at_risk": score >= self.threshold}

    def explain(self, history):
        with _shap_lock:
            return self.explainer.explain(history)

    def predict_many(self, history, batch_size=512):
        """Isoler les dossiers invalides sans imputer de mois entier ni entraîner le réseau."""
        if history.empty:
            return {}
        try:
            validate_history(history)
        except ValueError:
            ids = history["customer_id"].unique()
            if len(ids) == 1:
                return {}
            first = history["customer_id"].isin(ids[:len(ids) // 2])
            return (self.predict_many(history[first], batch_size)
                    | self.predict_many(history[~first], batch_size))
        x, ids = make_sequences(history, self.explainer.preprocessor)
        scores = {}
        for start in range(0, len(x), batch_size):
            part = slice(start, start + batch_size)
            probabilities = predict_proba(self.explainer.model, x[part])
            scores.update(zip(ids[part].tolist(), probabilities.tolist(), strict=True))
        return scores
