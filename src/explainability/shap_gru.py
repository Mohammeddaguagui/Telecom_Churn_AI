"""Explication locale des scores du GRU par permutations sur l'échelle de probabilité."""

import hashlib
import json

import joblib
import numpy as np
import shap

from src.data.prepare import make_sequences
from src.data.schema import CONTRACTS, FEATURES, MONTHS, NUMERIC, SEED, validate_history
from src.models.gru import DATA, MODEL_DIR, load_model, predict_proba

REFERENCE_SIZE = 32
PERMUTATIONS = 32
TOLERANCE = 1e-6
ENCODED = NUMERIC + [f"contract_type_{name}" for name in sorted(CONTRACTS)]


def flatten_sequences(x):
    """Un seul masque par contrat et par mois pour préserver le codage exclusif."""
    if x.ndim != 3 or x.shape[1:] != (len(MONTHS), len(ENCODED)) or not len(x):
        raise ValueError("Séquences attendues de forme (clients, 6, 12).")
    if not np.isfinite(x).all():
        raise ValueError("Séquences non finies.")
    indicators = x[:, :, len(NUMERIC):]
    if not np.isin(indicators, [0, 1]).all() or not (indicators.sum(axis=2) == 1).all():
        raise ValueError("Un seul type de contrat est requis par mois.")
    codes = indicators.argmax(axis=2, keepdims=True)
    return np.concatenate([x[:, :, :len(NUMERIC)], codes], axis=2).reshape(len(x), -1)


def restore_sequences(rows):
    """Reformer les 12 entrées du GRU après chaque combinaison proposée par SHAP."""
    if rows.ndim != 2 or rows.shape[1] != len(MONTHS) * len(FEATURES):
        raise ValueError("SHAP attend 60 valeurs par historique.")
    values = rows.reshape(len(rows), len(MONTHS), len(FEATURES))
    codes = values[:, :, -1]
    if not np.isin(codes, np.arange(len(CONTRACTS))).all():
        raise ValueError("Code de contrat invalide.")
    indicators = np.eye(len(CONTRACTS), dtype=np.float32)[codes.astype(int)]
    return np.concatenate([values[:, :, :-1], indicators], axis=2).astype(np.float32)


def sample_reference(path, size=REFERENCE_SIZE):
    with np.load(path, allow_pickle=False) as train:
        ids = train["customer_ids"]
        x = train["X"]
    if not 1 <= size <= len(ids) or len(ids) != len(x) or len(set(ids)) != len(ids):
        raise ValueError("Échantillon de référence invalide.")
    indices = np.random.default_rng(SEED).choice(len(ids), size, replace=False)
    return x[indices], ids[indices].tolist()


def explain_sequence(model, x, reference, permutations=PERMUTATIONS):
    """Expliquer une seule séquence pour obtenir les mêmes résultats quel que soit le lot."""
    row = flatten_sequences(x)
    background = flatten_sequences(reference)
    if len(row) != 1 or permutations < 1:
        raise ValueError("Fournir un client et au moins une permutation.")

    def predict_rows(rows):
        return predict_proba(model, restore_sequences(rows)).astype(float)

    score = float(predict_proba(model, x)[0])
    expected = float(predict_proba(model, reference).mean(dtype=float))
    # Cette version de SHAP utilise le générateur global NumPy. Rétablir son état.
    state = np.random.get_state()
    try:
        masker = shap.maskers.Independent(background, max_samples=len(background))
        explainer = shap.PermutationExplainer(predict_rows, masker, seed=SEED)
        budget = permutations * (2 * row.shape[1] + 1)
        explanation = explainer(row, max_evals=budget, silent=True)
    finally:
        np.random.set_state(state)

    if explanation.values.shape != row.shape or explanation.base_values.shape != (1,):
        raise ValueError("Dimensions SHAP inattendues.")
    base = float(explanation.base_values[0])
    monthly = explanation.values[0].reshape(len(MONTHS), len(FEATURES))
    # Additionner les valeurs signées avant de classer les facteurs par amplitude.
    totals = monthly.sum(axis=0)
    error = abs(base + float(totals.sum()) - score)
    if not np.isfinite(monthly).all() or not np.isfinite(base):
        raise ValueError("Résultat SHAP non fini.")
    if abs(base - expected) > TOLERANCE or error > TOLERANCE:
        raise ValueError("La référence ou la somme SHAP ne correspond pas au GRU.")
    factors = sorted(
        [{"feature": name, "contribution": float(value)}
         for name, value in zip(FEATURES, totals, strict=True)],
        key=lambda factor: -abs(factor["contribution"]),
    )
    return {
        "score": score, "base_value": base, "additivity_error": error,
        "factors": factors, "monthly_contributions": monthly.tolist(),
    }


class GRUExplainer:
    """Charger une fois le GRU, ses transformations et la référence d'entraînement."""

    def __init__(self, directory=MODEL_DIR, data=DATA):
        config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
        metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        self.version = "gru-" + hashlib.sha256((directory / "model.pt").read_bytes()).hexdigest()[:12]
        if self.version != config["model_version"]:
            raise ValueError("Version du modèle incohérente.")
        self.preprocessor = joblib.load(directory / "preprocessor.joblib")
        if (metadata["months"] != MONTHS or metadata["feature_names"] != ENCODED
                or self.preprocessor.get_feature_names_out().tolist() != ENCODED
                or (data / "preprocessor.joblib").read_bytes() != (directory / "preprocessor.joblib").read_bytes()):
            raise ValueError("Prétraitement ou ordre des variables incompatible avec le GRU.")
        self.model = load_model(directory)
        self.reference, self.reference_ids = sample_reference(data / "train.npz")

    def explain(self, history):
        validate_history(history)
        x, ids = make_sequences(history, self.preprocessor)
        result = explain_sequence(self.model, x, self.reference)
        return {"customer_id": str(ids[0]), "reference_date": MONTHS[-1],
                "model_version": self.version, **result}
