"""Contrôles de la reconstruction temporelle et de l'additivité des explications."""

import numpy as np
import pandas as pd
import pytest
import torch

from src.data.schema import FEATURES, NUMERIC
from src.explainability.shap_gru import (
    GRUExplainer, REFERENCE_SIZE, TOLERANCE, explain_sequence, flatten_sequences,
    restore_sequences, sample_reference,
)
from src.models.gru import DATA, MODEL_DIR, ROOT, predict_proba


def test_contracts_and_months_round_trip():
    x = np.zeros((3, 6, 12), dtype=np.float32)
    x[:, :, 0] = np.arange(6)
    x[:, :, len(NUMERIC):] = np.eye(3)[:, None, :]
    rows = flatten_sequences(x)
    assert rows.shape == (3, 60)
    np.testing.assert_array_equal(restore_sequences(rows), x)
    rows[0, 9] = 2
    swapped = restore_sequences(rows)
    np.testing.assert_array_equal(swapped[0, 0, -3:], [0, 0, 1])
    np.testing.assert_array_equal(swapped[0, 1:], x[0, 1:])
    rows[0, 9] = 0.5
    with pytest.raises(ValueError, match="Code"):
        restore_sequences(rows)


def test_reject_invalid_inputs():
    x = np.zeros((1, 6, 12))
    with pytest.raises(ValueError, match="contrat"):
        flatten_sequences(x)
    with pytest.raises(ValueError, match="forme"):
        flatten_sequences(x[:, :5])
    with pytest.raises(ValueError, match="60"):
        restore_sequences(np.zeros((1, 59)))
    x[0, 1, 2] = np.nan
    with pytest.raises(ValueError, match="finies"):
        flatten_sequences(x)


def test_signed_monthly_contributions_cancel():
    # Modèle de contrôle dont les effets opposés en janvier et juin s'annulent.
    class Difference(torch.nn.Module):
        def forward(self, x):
            return x[:, 0, 0] - x[:, 5, 0]

    reference = np.zeros((3, 6, 12), dtype=np.float32)
    reference[:, :, -1] = 1
    x = reference[:1].copy()
    x[0, [0, 5], 0] = 1
    result = explain_sequence(Difference(), x, reference, permutations=2)
    monthly = np.array(result["monthly_contributions"])
    assert monthly.shape == (6, 10)
    assert monthly[0, 0] > 0 and monthly[5, 0] < 0
    assert result["score"] == result["base_value"] == 0.5
    assert all(abs(f["contribution"]) < TOLERANCE for f in result["factors"])


def test_reference_uses_only_sequences_and_ids(tmp_path):
    path = tmp_path / "train.npz"
    np.savez(path, X=np.arange(50), customer_ids=np.arange(50).astype(str))
    sample, ids = sample_reference(path)
    assert len(set(ids)) == REFERENCE_SIZE
    assert sample.astype(str).tolist() == ids == sample_reference(path)[1]


@pytest.mark.skipif(not (MODEL_DIR / "model.pt").exists() or not (DATA / "test_scores.csv").exists(),
                    reason="Nécessite les résultats locaux de phase 3.")
def test_real_gru_reference_and_additivity():
    explainer = GRUExplainer()
    with np.load(DATA / "train.npz", allow_pickle=False) as train:
        assert set(explainer.reference_ids) <= set(train["customer_ids"])
    for name in ("validation", "test"):
        with np.load(DATA / f"{name}.npz", allow_pickle=False) as data:
            assert set(explainer.reference_ids).isdisjoint(data["customer_ids"])

    history = pd.read_csv(ROOT / "data" / "raw" / "history.csv")
    customer = history[history["customer_id"] == "C01650"]
    result = explainer.explain(customer)
    replay = explainer.explain(customer.iloc[::-1])
    np.testing.assert_allclose(result["monthly_contributions"], replay["monthly_contributions"],
                               rtol=0, atol=TOLERANCE)
    scores = pd.read_csv(DATA / "test_scores.csv").set_index("customer_id")
    assert result["model_version"] == scores.loc["C01650", "model_version"]
    assert result["score"] == pytest.approx(scores.loc["C01650", "score"], abs=TOLERANCE)
    base = predict_proba(explainer.model, explainer.reference).mean(dtype=float)
    assert result["base_value"] == pytest.approx(base, abs=TOLERANCE)
    contributions = np.array(result["monthly_contributions"])
    factors = {f["feature"]: f["contribution"] for f in result["factors"]}
    assert set(factors) == set(FEATURES)
    assert list(factors) == sorted(factors, key=lambda key: -abs(factors[key]))
    np.testing.assert_allclose([factors[f] for f in FEATURES], contributions.sum(axis=0))
    assert abs(base + sum(factors.values()) - result["score"]) <= TOLERANCE
    with pytest.raises(ValueError, match="six mois"):
        explainer.explain(customer.iloc[:-1])
