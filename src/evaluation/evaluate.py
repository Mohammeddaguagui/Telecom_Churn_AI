"""Comparer les scores déjà écrits aux cibles, sans réentraîner le modèle."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .metrics import evaluate_scores, top_decile
from .plots import plot_evaluation, plot_training

ROOT = Path(__file__).resolve().parents[2]


def compare(data, selection):
    path = data / "test_scores.csv"
    frame = pd.read_csv(path, converters={"score": float})
    if not frame["model_version"].eq(selection["model_version"]).all():
        raise ValueError("Les prédictions proviennent d'un autre modèle.")
    with np.load(data / "test.npz", allow_pickle=False) as test:
        ids = test["customer_ids"]
        labels = test["y"]
    if (not frame["customer_id"].is_unique or len(frame) != len(ids)
            or set(frame["customer_id"]) != set(ids)):
        raise ValueError("Les clients du fichier de scores et du test diffèrent.")
    for name in ("train", "validation"):
        with np.load(data / f"{name}.npz", allow_pickle=False) as other:
            if not set(ids).isdisjoint(other["customer_ids"]):
                raise ValueError(f"Chevauchement de clients avec {name}.")

    # L'ordre du CSV ne doit pas influer sur la correspondance score-cible.
    frame = frame.set_index("customer_id").loc[ids].reset_index()
    scores = frame["score"].to_numpy()
    threshold = selection["threshold"]
    metrics = evaluate_scores(labels, scores, ids, threshold)
    metrics["model_version"] = selection["model_version"]
    metrics["scores_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    frame["predicted_churn"] = (scores >= threshold).astype(int)
    frame["churn"] = labels
    frame["top_10_percent"] = top_decile(scores, ids)
    return frame, metrics


def run():
    data = ROOT / "data" / "processed"
    reports = ROOT / "reports"
    selection = json.loads((reports / "selection_gru.json").read_text(encoding="utf-8"))
    frame, metrics = compare(data, selection)
    frame.to_csv(data / "test_comparison.csv", index=False)
    summary = json.dumps(metrics, indent=2, allow_nan=False)
    (reports / "metrics_gru.json").write_text(summary + "\n", encoding="utf-8")
    figures = reports / "figures"
    figures.mkdir(exist_ok=True)
    history = pd.read_csv(reports / "entrainement_gru.csv")
    plot_training(history, selection, figures / "entrainement_gru.png")
    plot_evaluation(frame, metrics, figures / "evaluation_gru.png")
    print(summary)


if __name__ == "__main__":
    run()
