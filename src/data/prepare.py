"""Séparation par client et préparation des entrées temporelles du GRU."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .schema import FEATURES, MONTHS, NUMERIC, SEED, sorted_history


def split_customers(history, seed=SEED):
    """Tirage indépendant des cibles et de l'ordre des lignes."""
    ids = np.sort(history["customer_id"].unique().astype(str))
    shuffled = np.random.default_rng(seed).permutation(ids)
    train_end = len(ids) * 70 // 100
    val_end = len(ids) * 85 // 100
    return {
        "train": shuffled[:train_end],
        "validation": shuffled[train_end:val_end],
        "test": shuffled[val_end:],
    }


def fit_preprocessor(train_history):
    numeric = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    categorical = make_pipeline(
        SimpleImputer(strategy="most_frequent"),
        OneHotEncoder(sparse_output=False, handle_unknown="error"),
    )
    preprocessor = ColumnTransformer(
        [("numbers", numeric, NUMERIC), ("contracts", categorical, ["contract_type"])],
        verbose_feature_names_out=False,
    )
    return preprocessor.fit(train_history[FEATURES])


def make_sequences(history, preprocessor):
    """Renvoie X et ses identifiants alignés, sans nécessiter la cible future."""
    ordered = sorted_history(history)
    ids = ordered["customer_id"].drop_duplicates().to_numpy(dtype=str)
    values = preprocessor.transform(ordered[FEATURES]).astype(np.float32)
    if not np.isfinite(values).all():
        raise ValueError("Séquences non finies.")
    return values.reshape(len(ids), len(MONTHS), -1), ids
