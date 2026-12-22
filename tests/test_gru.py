"""Contrôles du réseau, du rechargement et de la séparation des réponses."""

import json

import numpy as np
import pandas as pd
import pytest
import torch

from src.evaluation.evaluate import compare
from src.models.gru import DATA, MODEL_DIR, ROOT, ChurnGRU, load_model, predict_proba
from src.models.predict import score_customer, score_file
from src.models.train import select_threshold, train_epoch


def test_logits_and_probability():
    model = ChurnGRU(12, 16)
    with torch.no_grad():
        model.output.weight.zero_()
        model.output.bias.fill_(-2)
    x = torch.zeros(1, 6, 12)
    assert model(x).shape == (1,)
    assert model(x).item() == -2
    assert predict_proba(model, x)[0] == pytest.approx(1 / (1 + np.exp(2)))
    with pytest.raises(ValueError, match="Forme"):
        predict_proba(model, torch.zeros(3, 5, 12))
    with pytest.raises(ValueError, match="finies"):
        predict_proba(model, torch.full_like(x, float("nan")))


def test_training_and_reload(tmp_path):
    torch.manual_seed(5)
    architecture = {"input_size": 12, "hidden_size": 8, "months": 6}
    model = ChurnGRU(**architecture)
    x = torch.randn(16, 6, 12)
    y = torch.arange(16).float() % 2
    before = model.gru.weight_ih_l0.detach().clone()
    loss = train_epoch(model, torch.optim.Adam(model.parameters()), torch.nn.BCEWithLogitsLoss(),
                       x, y, 8, torch.Generator().manual_seed(5))
    assert np.isfinite(loss)
    assert not torch.equal(before, model.gru.weight_ih_l0)
    torch.save({"architecture": architecture, "state_dict": model.state_dict()},
               tmp_path / "model.pt")
    np.testing.assert_array_equal(predict_proba(model, x), predict_proba(load_model(tmp_path), x))


def test_threshold_selection():
    # F1 = 2/3 avec un seul positif prédit ou quatre. Le seuil le plus élevé gagne.
    threshold, f1 = select_threshold([1, 0, 0, 1], [0.9, 0.8, 0.6, 0.1])
    assert threshold == 0.9
    assert f1 == pytest.approx(2 / 3)


def test_compare_by_id_and_reject_overlap(tmp_path):
    frame = pd.DataFrame({"customer_id": ["B", "A"], "score": [0.1, 0.9],
                          "model_version": "example"})
    frame.to_csv(tmp_path / "test_scores.csv", index=False)
    np.savez(tmp_path / "test.npz", customer_ids=["A", "B"], y=[1, 0])
    np.savez(tmp_path / "train.npz", customer_ids=["C"])
    np.savez(tmp_path / "validation.npz", customer_ids=["D"])
    selection = {"model_version": "example", "threshold": 0.5}
    _, metrics = compare(tmp_path, selection)
    assert metrics["roc_auc"] == 1
    np.savez(tmp_path / "train.npz", customer_ids=["A"])
    with pytest.raises(ValueError, match="Chevauchement"):
        compare(tmp_path, selection)


@pytest.mark.skipif(not (MODEL_DIR / "model.pt").exists() or not (DATA / "test_scores.csv").exists(),
                    reason="Nécessite les poids et les prédictions locales de la phase 3.")
def test_saved_gru_without_targets(tmp_path):
    """Vérification réelle depuis history.csv, sans ouvrir les fichiers contenant y."""
    from src.data.prepare import make_sequences
    import joblib

    scores = pd.read_csv(DATA / "test_scores.csv", converters={"score": float})
    history = pd.read_csv(ROOT / "data" / "raw" / "history.csv")
    test_history = history[history["customer_id"].isin(scores["customer_id"])]
    x, ids = make_sequences(test_history, joblib.load(MODEL_DIR / "preprocessor.joblib"))
    np.savez(tmp_path / "inputs.npz", X=x, customer_ids=ids)
    score_file(tmp_path / "inputs.npz", tmp_path / "scores.csv")
    replay = pd.read_csv(tmp_path / "scores.csv", converters={"score": float})
    pd.testing.assert_frame_equal(scores, replay, rtol=1e-6, atol=1e-7)
    config = json.loads((MODEL_DIR / "config.json").read_text(encoding="utf-8"))
    assert replay["model_version"].eq(config["model_version"]).all()
    first = score_customer(ids[0], ROOT / "data" / "raw" / "history.csv")
    assert first == pytest.approx(scores["score"].iloc[0], abs=1e-6)
