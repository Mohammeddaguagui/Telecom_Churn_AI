"""Contrôles de la simulation, des séquences et des fichiers de la phase 2."""

import json

import joblib
import numpy as np
import pandas as pd
import pytest

from src.data.pipeline import run
from src.data.prepare import fit_preprocessor, make_sequences, split_customers
from src.data.schema import FEATURES, MONTHS, NUMERIC, TARGET_MONTH, validate_data
from src.data.simulate import simulate


def test_reproducible_simulation():
    history, targets = simulate(100, seed=17)
    repeat, repeat_targets = simulate(100, seed=17)
    pd.testing.assert_frame_equal(history, repeat)
    pd.testing.assert_frame_equal(targets, repeat_targets)
    assert not targets.equals(simulate(100, seed=18)[1])
    validate_data(history, targets)
    assert len(history) == 600 and len(targets) == 100
    assert set(targets["churn"]) == {0, 1}
    assert targets["target_month"].unique().tolist() == [TARGET_MONTH]
    assert history["month_end"].max() < TARGET_MONTH


@pytest.mark.parametrize("column,value,error", [
    ("internet_gb", np.nan, "manquante"),
    ("internet_gb", -0.1, "hors limites"),
    ("recent_promotion", 2, "hors limites"),
    ("payment_delay_days", 32, "hors limites"),
    ("contract_type", "unknown", "Contrat inconnu"),
    ("tenure_months", 200, "Ancienneté"),
    ("outstanding_mad", 900, "Solde"),
    ("month_end", "2026-07-31", "Calendrier"),
    ("month_end", MONTHS[1], "Doublon"),
])
def test_invalid_history(column, value, error):
    history, targets = simulate(10)
    history.loc[0, column] = value
    with pytest.raises(ValueError, match=error):
        validate_data(history, targets)


def test_reject_missing_month_and_internal_fields():
    history, targets = simulate(10)
    with pytest.raises(ValueError, match="Identifiant"):
        validate_data(history.assign(customer_id=123), targets)
    with pytest.raises(ValueError, match="six mois"):
        validate_data(history.iloc[1:], targets)
    with pytest.raises(ValueError, match="colonnes"):
        validate_data(history.assign(probability=0.7), targets)


def test_invalid_targets():
    history, targets = simulate(10)
    for invalid in (targets.iloc[1:], pd.concat([targets, targets.iloc[:1]]),
                    targets.replace({"C00001": "C99999"})):
        with pytest.raises(ValueError, match="une cible"):
            validate_data(history, invalid)
    with pytest.raises(ValueError, match="binaire"):
        validate_data(history, targets.assign(churn=3))
    with pytest.raises(ValueError, match="Mois"):
        validate_data(history, targets.assign(target_month=MONTHS[-1]))


def test_split_is_independent_of_row_order():
    history, _ = simulate(100)
    original = split_customers(history)
    shuffled = split_customers(history.sample(frac=1, random_state=2))
    for name in original:
        np.testing.assert_array_equal(original[name], shuffled[name])


def test_single_customer_and_imputation():
    history, _ = simulate(80)
    train = history.iloc[6:]
    transformer = fit_preprocessor(train)
    customer = history.iloc[:6].copy()
    customer.loc[0, "internet_gb"] = np.nan
    customer.loc[1, "contract_type"] = np.nan
    x, ids = make_sequences(customer, transformer)
    assert x.shape == (1, 6, 12)
    assert ids.tolist() == ["C00001"]
    expected = customer.copy()
    expected.loc[0, "internet_gb"] = train["internet_gb"].median()
    expected.loc[1, "contract_type"] = train["contract_type"].mode()[0]
    np.testing.assert_array_equal(x, make_sequences(expected, transformer)[0])


def test_pipeline_files_and_no_leakage(tmp_path):
    # Un dossier temporaire évite de remplacer les résultats locaux pendant les tests.
    run(tmp_path)
    raw = tmp_path / "data" / "raw"
    output = tmp_path / "data" / "processed"
    history = pd.read_csv(raw / "history.csv")
    targets = pd.read_csv(raw / "targets.csv")
    validate_data(history, targets)
    assert len(history) == 30_000 and len(targets) == 5_000
    assert (tmp_path / "reports" / "figures" / "usages.png").stat().st_size > 0
    assert (tmp_path / "reports" / "analyse_entrainement.md").is_file()

    transformer = joblib.load(output / "preprocessor.joblib")
    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["months"] == MONTHS
    assert metadata["input_columns"] == FEATURES
    assert metadata["feature_names"] == transformer.get_feature_names_out().tolist()
    assert metadata["feature_names"] == NUMERIC + [
        "contract_type_annual", "contract_type_monthly", "contract_type_two_year"
    ]

    seen = set()
    labels = targets.set_index("customer_id")["churn"]
    for name, count in [("train", 3500), ("validation", 750), ("test", 750)]:
        with np.load(output / f"{name}.npz", allow_pickle=False) as data:
            ids, x, y = data["customer_ids"], data["X"], data["y"]
        assert len(set(ids)) == len(ids) == count == metadata["split_sizes"][name]
        assert seen.isdisjoint(ids)
        seen.update(ids)
        assert x.shape == (count, 6, 12) and x.dtype == np.float32
        assert np.isfinite(x).all()
        assert y.shape == (count,)
        np.testing.assert_array_equal(y, labels.loc[ids])
        np.testing.assert_array_equal(x[:, :, -3:].sum(axis=2), 1)

        if name == "train":
            train = history[history["customer_id"].isin(ids)]
            imputer, scaler = transformer.named_transformers_["numbers"]
            np.testing.assert_allclose(imputer.statistics_, train[NUMERIC].median())
            np.testing.assert_allclose(scaler.mean_, train[NUMERIC].mean())
            np.testing.assert_allclose(scaler.var_, train[NUMERIC].var(ddof=0))
            assert scaler.n_samples_seen_ == 21_000
            encoder = transformer.named_transformers_["contracts"][-1]
            assert list(encoder.categories_[0]) == sorted(train["contract_type"].unique())
            shuffled = train.sample(frac=1, random_state=7)
            replay, replay_ids = make_sequences(shuffled, transformer)
            np.testing.assert_array_equal(replay_ids, ids)
            np.testing.assert_array_equal(replay, x)
            # Retrouver les six consommations originales dans l'ordre chronologique.
            original = train.sort_values(["customer_id", "month_end"])
            restored = scaler.inverse_transform(x[:, :, :len(NUMERIC)].reshape(-1, len(NUMERIC)))
            np.testing.assert_allclose(restored[:, 0], original["internet_gb"], atol=0.0001)
    assert seen == set(history["customer_id"])
