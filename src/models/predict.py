"""Enregistrer les scores avant toute comparaison avec les réponses du test."""

import argparse
import hashlib
import json

import joblib
import numpy as np
import pandas as pd
import torch

from src.data.prepare import make_sequences
from src.data.schema import validate_history
from .gru import DATA, MODEL_DIR, ROOT, load_model, predict_proba


def score_customer(customer_id, history_path, directory=MODEL_DIR):
    """Rejouer une prédiction depuis le seul historique brut."""
    history = pd.read_csv(history_path)
    customer = history[history["customer_id"] == customer_id]
    if customer.empty:
        raise ValueError(f"Client inconnu {customer_id}.")
    validate_history(customer)
    preprocessor = joblib.load(directory / "preprocessor.joblib")
    x, _ = make_sequences(customer, preprocessor)
    return float(predict_proba(load_model(directory), x)[0])


def score_file(source, destination, directory=MODEL_DIR):
    """Fonctionne même si l'archive ne contient aucune cible."""
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    version = "gru-" + hashlib.sha256((directory / "model.pt").read_bytes()).hexdigest()[:12]
    if version != config["model_version"]:
        raise ValueError("Poids et configuration incompatibles.")
    model = load_model(directory)
    with np.load(source, allow_pickle=False) as inputs:
        x = inputs["X"]
        ids = inputs["customer_ids"]
    scores = predict_proba(model, x)
    if len(set(ids)) != len(ids) or len(scores) != len(ids):
        raise ValueError("Identifiants incompatibles avec les scores.")
    frame = pd.DataFrame({"customer_id": ids, "score": scores.astype(float),
                          "model_version": version})
    frame.to_csv(destination, index=False)
    print(f"{len(frame)} scores sauvegardés sans lecture des réponses.")
    print(frame.head(5).to_string(index=False))
    print("SHA-256", hashlib.sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__":
    torch.set_num_threads(1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer-id", help="Calculer un seul score depuis history.csv")
    args = parser.parse_args()
    if args.customer_id:
        score = score_customer(args.customer_id, ROOT / "data" / "raw" / "history.csv")
        print(f"{args.customer_id} | score du GRU {score:.6f} ({score:.2%})")
    else:
        score_file(DATA / "test.npz", DATA / "test_scores.csv")
