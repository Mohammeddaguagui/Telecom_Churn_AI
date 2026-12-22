"""Mesures de classement et résultats au seuil fixé sur la validation."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def top_decile(scores, customer_ids):
    """Sélectionner exactement le dixième supérieur, arrondi à l'entier supérieur."""
    scores = np.asarray(scores, dtype=float)
    ids = np.asarray(customer_ids, dtype=str)
    if scores.ndim != 1 or not scores.size or ids.shape != scores.shape:
        raise ValueError("Il faut un score et un identifiant par client.")
    if not np.isfinite(scores).all() or np.any((scores < 0) | (scores > 1)):
        raise ValueError("Chaque score doit être compris entre 0 et 1.")
    if len(np.unique(ids)) != len(ids):
        raise ValueError("Identifiants dupliqués.")
    # La dernière clé est prioritaire. Les identifiants départagent les scores égaux.
    order = np.lexsort((ids, -scores))
    k = (len(scores) + 9) // 10
    selected = np.zeros(len(scores), dtype=bool)
    selected[order[:k]] = True
    return selected


def evaluate_scores(y, scores, customer_ids, threshold):
    scores = np.asarray(scores, dtype=float)
    y = np.asarray(y)
    selected = top_decile(scores, customer_ids)
    if y.shape != scores.shape or not np.isin(y, [0, 1]).all():
        raise ValueError("Une cible binaire par score est nécessaire.")
    if not 0 <= threshold <= 1:
        raise ValueError("Seuil incorrect.")
    n = len(y)
    departures = int(y.sum())
    k = int(selected.sum())
    hits = int(y[selected].sum())
    cutoff = float(scores[selected].min())
    positive = scores >= threshold
    tp = int(y[positive].sum())
    fp = int(positive.sum()) - tp
    fn = departures - tp
    tn = n - departures - fp
    return {
        "customers": n, "departures": departures, "stayed": n - departures,
        "prevalence": departures / n,
        "pr_auc_ap": float(average_precision_score(y, scores)) if departures else None,
        "roc_auc": float(roc_auc_score(y, scores)) if 0 < departures < n else None,
        "top_count": k, "top_departures": hits, "top_cutoff": cutoff,
        "ties_at_cutoff": int((scores == cutoff).sum()),
        "recall_at_10": hits / departures if departures else None,
        "precision_at_10": hits / k,
        "threshold": threshold,
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    }
