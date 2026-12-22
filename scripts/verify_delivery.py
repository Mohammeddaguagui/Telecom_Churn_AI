"""Rejouer les résultats depuis les historiques et les poids, sans réentraînement."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.backend import open_backend
from src.data.prepare import make_sequences, split_customers
from src.data.schema import validate_data
from src.evaluation.evaluate import compare
from src.models.gru import DATA, MODEL_DIR, ROOT, load_model, predict_proba

EXAMPLES = ("C02789", "C01650", "C00207", "C00008")


def verify():
    api = open_backend()
    model = load_model()
    prep = joblib.load(MODEL_DIR / "preprocessor.joblib")
    report = api.performance()
    if not report["matches_loaded_model"]:
        raise ValueError("Version des résultats différente des poids.")
    history = pd.read_csv(ROOT / "data/raw/history.csv")
    splits = split_customers(history)
    # Recalculer les scores avant de lire les étiquettes.
    test = history[history.customer_id.isin(splits["test"])]
    x, ids = make_sequences(test, prep)
    scores = pd.Series(predict_proba(model, x), index=ids)
    values, metrics = compare(DATA, report["selection"])
    if metrics != report["metrics"]:
        raise ValueError("Écart avec les métriques et l’empreinte archivées.")
    actual = scores.loc[values.customer_id].to_numpy()
    np.testing.assert_allclose(actual, values.score.to_numpy(), atol=1e-6, rtol=0)
    targets = pd.read_csv(ROOT / "data/raw/targets.csv")
    validate_data(history, targets)
    labels = targets.set_index("customer_id").churn
    counts = {}
    for name, members in splits.items():
        with np.load(DATA / f"{name}.npz", allow_pickle=False) as saved:
            np.testing.assert_array_equal(np.sort(members), np.sort(saved["customer_ids"]))
            np.testing.assert_array_equal(labels.loc[saved["customer_ids"]], saved["y"])
            counts[name] = {"clients": len(members), "departures": int(saved["y"].sum())}
    cases = {}
    for cid in EXAMPLES:
        events = []
        result = api.recommend(cid, on_step=lambda key, update: events.append(key))
        if not result.get("preview") or result.get("recorded") or not result.get("factors"):
            raise ValueError(f"Aperçu indisponible pour {cid}.")
        explanation = result["base_value"] + sum(f["contribution"] for f in result["factors"])
        np.testing.assert_allclose(result["score"], explanation, atol=1e-6, rtol=0)
        rows = history[history.customer_id == cid].sort_values("month_end")
        pd.testing.assert_frame_equal(pd.DataFrame(api.get_history(cid))[rows.columns],
                                      rows.reset_index(drop=True), check_dtype=False)
        if cid in scores:
            np.testing.assert_allclose(result["score"], scores[cid], atol=1e-6, rtol=0)
        cases[cid] = {
            "split": next(k for k, v in splits.items() if cid in v),
            "churn": int(labels[cid]), "internet_gb": rows.internet_gb.tolist(), "nodes": events,
            **{key: result[key] for key in ("score", "base_value", "factors", "evaluated_rules",
                                          "action", "offer_id", "justification", "policy_version")},
        }
    return {"model_version": metrics["model_version"], "parameters": sum(p.numel() for p in model.parameters()),
            "splits": counts, "metrics": metrics, "max_score_difference": float(abs(actual-values.score).max()),
            "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Écrire une copie JSON du contrôle.")
    args = parser.parse_args()
    result = verify()
    if args.output:
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                               encoding="utf-8")
    print(result["model_version"], result["splits"], "Écart maximal", result["max_score_difference"])
    print(result["metrics"])
    for key, case in result["cases"].items():
        print(key, case["split"], case["churn"], f"{case['score']:.2%}", case["internet_gb"],
              case["justification"], case["factors"][:2])
