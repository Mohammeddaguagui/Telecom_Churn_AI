"""Champs et contrôles de la cohorte synthétique de 2026."""

import pandas as pd

SEED = 42
N_CUSTOMERS = 5_000
MONTHS = pd.date_range("2026-01-31", periods=6, freq="ME").strftime("%Y-%m-%d").tolist()
TARGET_MONTH = "2026-07-31"
CONTRACTS = ["monthly", "annual", "two_year"]
BOUNDS = {
    "internet_gb": (0, 500),
    "call_minutes": (0, 3000),
    "monthly_fee_mad": (50, 1000),
    "tenure_months": (1, 240),
    "complaints": (0, 10),
    "technical_incidents": (0, 10),
    "payment_delay_days": (0, 31),
    "outstanding_mad": (0, 1000),
    "recent_promotion": (0, 1),
}
NUMERIC = list(BOUNDS)
FEATURES = NUMERIC + ["contract_type"]
HISTORY_COLUMNS = ["customer_id", "month_end", *FEATURES]
TARGET_COLUMNS = ["customer_id", "target_month", "churn"]


def check_table(frame, columns):
    if frame.empty or not frame.columns.is_unique or set(frame.columns) != set(columns):
        raise ValueError(f"Table vide ou colonnes incorrectes. Champs attendus {columns}")
    if frame.isna().any().any():
        raise ValueError("Valeur manquante dans les données brutes.")
    ids = frame["customer_id"]
    if not pd.api.types.is_string_dtype(ids) or not ids.str.fullmatch(r"C[0-9]{5}").all():
        raise ValueError("Identifiant client invalide.")


def sorted_history(history):
    """Unicité et calendrier stricts avant toute conversion en séquences."""
    if history.duplicated(["customer_id", "month_end"]).any():
        raise ValueError("Doublon client-mois.")
    ordered = history.sort_values(["customer_id", "month_end"]).reset_index(drop=True)
    sizes = ordered.groupby("customer_id").size()
    if sizes.empty or not sizes.eq(len(MONTHS)).all():
        raise ValueError("Chaque client doit avoir six mois.")
    if ordered["month_end"].tolist() != MONTHS * len(sizes):
        raise ValueError("Calendrier incorrect ou mois non consécutifs.")
    return ordered


def validate_history(history):
    """Vérifie les données observables, y compris en l'absence de cible."""
    check_table(history, HISTORY_COLUMNS)
    ordered = sorted_history(history)
    for column, (low, high) in BOUNDS.items():
        values = ordered[column]
        if not pd.api.types.is_numeric_dtype(values) or not values.between(low, high).all():
            raise ValueError(f"Valeur hors limites pour {column}.")
        if column not in ("internet_gb", "monthly_fee_mad", "outstanding_mad"):
            if (values % 1 != 0).any():
                raise ValueError(f"Entier attendu pour {column}.")
    if not ordered["contract_type"].isin(CONTRACTS).all():
        raise ValueError("Contrat inconnu.")
    steps = ordered.groupby("customer_id")["tenure_months"].diff().dropna()
    if not steps.eq(1).all():
        raise ValueError("Ancienneté incohérente.")
    if (ordered["outstanding_mad"] > ordered["monthly_fee_mad"]).any():
        raise ValueError("Solde supérieur à la facture mensuelle.")


def validate_data(history, targets):
    validate_history(history)
    check_table(targets, TARGET_COLUMNS)
    if targets["customer_id"].duplicated().any() or set(targets["customer_id"]) != set(
        history["customer_id"]
    ):
        raise ValueError("Il faut exactement une cible par client.")
    if not targets["target_month"].eq(TARGET_MONTH).all():
        raise ValueError("Mois de la cible incorrect.")
    if not targets["churn"].isin([0, 1]).all():
        raise ValueError("La cible doit être binaire.")
