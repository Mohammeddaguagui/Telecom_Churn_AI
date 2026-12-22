"""Génération reproductible de six relevés par client et d'une cible séparée."""

import numpy as np
import pandas as pd

from .schema import CONTRACTS, MONTHS, N_CUSTOMERS, SEED, TARGET_MONTH


def simulate(n_customers=N_CUSTOMERS, seed=SEED):
    rng = np.random.default_rng(seed)
    n = n_customers
    size = (n, len(MONTHS))
    month = np.arange(len(MONTHS))
    ids = np.array([f"C{i:05d}" for i in range(1, n + 1)])

    # Les profils et paramètres latents restent dans le simulateur.
    plan = rng.choice([0, 1, 2], size=n, p=[0.35, 0.45, 0.20])
    contracts = rng.choice(CONTRACTS, size=n, p=[0.5, 0.32, 0.18])
    tenure = rng.integers(1, 85, size=(n, 1)) + month
    base_fee = np.choose(plan, [99, 199, 349])[:, None]
    increase = rng.choice([0, 20, 40], size=(n, 1), p=[0.78, 0.15, 0.07])
    fee = base_fee + increase * (month >= rng.integers(2, 6, size=(n, 1)))

    # Une promotion reste récente pendant le mois en cours et les deux précédents.
    events = rng.random((n, len(MONTHS) + 2)) < 0.075
    promo = (events[:, :-2] | events[:, 1:-1] | events[:, 2:]).astype(int)
    incident_rate = rng.gamma(1.4, 0.24, (n, 1))
    incidents = rng.poisson(incident_rate, size=size).clip(0, 10)
    complaints = rng.poisson(0.06 + 0.34 * incidents).clip(0, 10)

    payment_risk = rng.beta(1.3, 7.5, size=(n, 1))
    delayed = rng.random(size) < payment_risk
    delay = delayed * rng.integers(1, 29, size=size)
    unpaid = delayed & (rng.random(size) < 0.36)
    balance = np.round(unpaid * fee * rng.uniform(0.15, 1.0, size=size), 2)

    # Un même client garde son profil, avec une tendance et des variations mensuelles.
    slope = rng.choice([-0.13, 0.0, 0.08], size=(n, 1), p=[0.2, 0.55, 0.25])
    trend = 1 + slope * month
    base_gb = np.choose(plan, [12, 38, 85])[:, None] * rng.lognormal(0, 0.36, (n, 1))
    base_calls = rng.lognormal(5.4, 0.58, (n, 1))
    gb = base_gb * trend * np.exp(-0.08 * incidents + rng.normal(0, 0.16, size))
    calls = base_calls * (0.35 + 0.65 * trend) * rng.lognormal(0, 0.19, size)
    gb = gb.clip(0, 500).round(2)
    calls = calls.clip(0, 3000).round().astype(int)

    history = pd.DataFrame({
        "customer_id": np.repeat(ids, len(MONTHS)),
        "month_end": np.tile(MONTHS, n),
        "internet_gb": gb.ravel(),
        "call_minutes": calls.ravel(),
        "monthly_fee_mad": fee.ravel(),
        "tenure_months": tenure.ravel(),
        "complaints": complaints.ravel(),
        "technical_incidents": incidents.ravel(),
        "payment_delay_days": delay.ravel(),
        "outstanding_mad": balance.ravel(),
        "recent_promotion": promo.ravel(),
        "contract_type": np.repeat(contracts, len(MONTHS)),
    })

    # Le risque dépend notamment de l'évolution entre les deux premiers et derniers mois.
    drop = 1 - gb[:, -2:].mean(axis=1) / np.maximum(gb[:, :2].mean(axis=1), 1)
    logit = (
        -3.2
        + 2.8 * drop.clip(-0.5, 1)
        + 0.55 * complaints[:, -3:].sum(axis=1).clip(0, 5)
        + 0.22 * incidents[:, -3:].sum(axis=1).clip(0, 6)
        + 0.65 * (contracts == "monthly")
        + 0.45 * (tenure[:, -1] < 12)
        + 0.6 * (fee[:, -1] > fee[:, 0])
        + 0.35 * delayed[:, -3:].sum(axis=1)
        + 1.1 * unpaid[:, -1]
        - 0.55 * promo[:, -1]
        + rng.normal(0, 0.6, n)
    )
    probability = 1 / (1 + np.exp(-logit))
    targets = pd.DataFrame({
        "customer_id": ids,
        "target_month": TARGET_MONTH,
        "churn": rng.binomial(1, probability),
    })
    return history, targets
