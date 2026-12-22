"""Vérifications sur de petits classements dont les résultats sont calculables à la main."""

import numpy as np
import pytest

from src.evaluation.metrics import evaluate_scores, top_decile


def test_recall_at_10_rounding_and_ties():
    # 11 clients -> 2 places. B passe avant C au même score, indépendamment de la ligne.
    ids = list("ACBDEFGHIJK")
    scores = [0.95, 0.8, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.1, 0]
    labels = [1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0]
    result = evaluate_scores(labels, scores, ids, 0.8)
    assert result["top_count"] == 2
    assert result["ties_at_cutoff"] == 2
    assert result["recall_at_10"] == pytest.approx(1 / 3)
    assert result["precision_at_10"] == 0.5
    assert result["confusion"] == {"tp": 2, "fp": 1, "tn": 7, "fn": 1}
    assert set(np.asarray(ids)[top_decile(scores, ids)]) == {"A", "B"}
    assert set(np.asarray(ids[::-1])[top_decile(scores[::-1], ids[::-1])]) == {"A", "B"}


def test_pr_area_and_roc():
    metrics = evaluate_scores([1, 0, 1, 0], [0.9, 0.8, 0.4, 0.1], list("ABCD"), 0.5)
    assert metrics["pr_auc_ap"] == pytest.approx((1 + 2 / 3) / 2)
    assert metrics["roc_auc"] == 0.75
    assert metrics["recall_at_10"] == 0.5


def test_undefined_metrics():
    for label in (0, 1):
        result = evaluate_scores([label] * 10, [0.5] * 10, np.arange(10), 0.5)
        assert result["top_count"] == 1
        assert result["roc_auc"] is None
        if label == 0:
            assert result["recall_at_10"] is None
            assert result["pr_auc_ap"] is None
        else:
            assert result["recall_at_10"] == 0.1
            assert result["pr_auc_ap"] == 1.0


@pytest.mark.parametrize("labels,scores,ids", [
    ([], [], []),
    ([1], [np.nan], ["A"]),
    ([1, 0], [0.2, 0.5], ["A", "A"]),
    ([1, 2], [0.2, 0.5], ["A", "B"]),
    ([1], [0.2, 0.5], ["A", "B"]),
])
def test_invalid_metrics(labels, scores, ids):
    with pytest.raises(ValueError):
        evaluate_scores(labels, scores, ids, 0.5)
