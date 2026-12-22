"""Exécuter la phase 2 depuis la racine avec python -m src.data.pipeline."""

import json
from pathlib import Path

import joblib
import numpy as np

from .analysis import write_report
from .prepare import fit_preprocessor, make_sequences, split_customers
from .schema import FEATURES, MONTHS, SEED, TARGET_MONTH, validate_data
from .simulate import simulate

ROOT = Path(__file__).resolve().parents[2]


def run(root=ROOT):
    raw = root / "data" / "raw"
    processed = root / "data" / "processed"
    reports = root / "reports"
    for folder in (raw, processed, reports / "figures"):
        folder.mkdir(parents=True, exist_ok=True)

    history, targets = simulate()
    validate_data(history, targets)
    history.to_csv(raw / "history.csv", index=False)
    targets.to_csv(raw / "targets.csv", index=False)
    print(f"{len(history)} observations mensuelles et {len(targets)} cibles validées.")

    splits = split_customers(history)
    train = history[history["customer_id"].isin(splits["train"])]
    train_targets = targets[targets["customer_id"].isin(splits["train"])]
    write_report(train, train_targets, reports)

    preprocessor = fit_preprocessor(train)
    joblib.dump(preprocessor, processed / "preprocessor.joblib")
    metadata = {
        "seed": SEED,
        "months": MONTHS,
        "target_month": TARGET_MONTH,
        "input_columns": FEATURES,
        "feature_names": preprocessor.get_feature_names_out().tolist(),
        "split_sizes": {name: len(ids) for name, ids in splits.items()},
    }
    (processed / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )

    # Aligner les cibles par identifiant, sans dépendre de l'ordre des deux tables.
    labels = targets.set_index("customer_id")["churn"]
    for name, customers in splits.items():
        subset = history[history["customer_id"].isin(customers)]
        x, ids = make_sequences(subset, preprocessor)
        y = labels.loc[ids].to_numpy(dtype=np.int64)
        np.savez_compressed(processed / f"{name}.npz", X=x, y=y, customer_ids=ids)
        print(f"{name}  X {x.shape}  y {y.shape}")


if __name__ == "__main__":
    run()
