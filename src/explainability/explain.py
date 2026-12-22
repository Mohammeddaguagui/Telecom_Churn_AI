"""Expliquer un historique ou reproduire les quatre exemples de la phase 3."""

import argparse
import json

import numpy as np
import pandas as pd
import shap
import torch
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

from src.data.schema import FEATURES, MONTHS, SEED
from src.models.gru import DATA, REPORTS, ROOT
from .shap_gru import GRUExplainer, PERMUTATIONS

EXAMPLES = ["C01650", "C02789", "C00008", "C00006"]
LABELS = {
    "internet_gb": "Internet",
    "call_minutes": "Appels",
    "monthly_fee_mad": "Tarif mensuel",
    "tenure_months": "Ancienneté",
    "complaints": "Réclamations",
    "technical_incidents": "Incidents techniques",
    "payment_delay_days": "Retards de paiement",
    "outstanding_mad": "Impayés",
    "recent_promotion": "Promotion récente",
    "contract_type": "Type de contrat",
}


def percent(value):
    return f"{100 * value:.2f} %".replace(".", ",")


def points(value):
    return f"{100 * value:+.2f}".replace(".", ",")


def display(result):
    print(f"\n{result['customer_id']} | référence {percent(result['base_value'])} | "
          f"score GRU {percent(result['score'])}")
    for factor in result["factors"][:3]:
        print(f"  {LABELS[factor['feature']]:22} {points(factor['contribution']):>7} points")
    rest = sum(f["contribution"] for f in result["factors"][3:])
    print(f"  Autres variables       {points(rest):>7} points")
    print(f"  Écart de reconstruction {result['additivity_error']:.2e}")


def plot_factors(results, output):
    columns = [{f["feature"]: f["contribution"] for f in r["factors"]} for r in results]
    features = sorted(FEATURES, key=lambda key: -sum(abs(col[key]) for col in columns))
    values = np.array([[col[key] for col in columns] for key in features])
    fig = Figure(figsize=(10, 6.9), facecolor="white")
    fig.text(0.055, 0.93, "Ce qui fait varier le score du GRU", fontsize=19,
             weight="bold", color="#19334b")
    fig.text(0.055, 0.87, f"Référence commune de {percent(results[0]['base_value'])}   /   "
             "Contributions de janvier à juin en points de pourcentage", color="#485f72", fontsize=11)
    ax = fig.add_axes([0.265, 0.12, 0.69, 0.62])
    colors = LinearSegmentedColormap.from_list("signed", ["#00666d", "#f5f7f9", "#ad3f1a"])
    limit = max(np.max(np.abs(values)), 1e-8)
    ax.imshow(values, cmap=colors, vmin=-limit, vmax=limit, aspect="auto")
    for (row, col), value in np.ndenumerate(values):
        ax.text(col, row, points(value), ha="center", va="center", fontsize=11,
                color="white" if abs(value) > 0.73 * limit else "#0c2030")
    ax.set_xticks(range(len(results)), [f"{r['customer_id']}\n{percent(r['score'])}" for r in results],
                  weight="bold", fontsize=11)
    ax.set_yticks(range(len(features)), [LABELS[k] for k in features], fontsize=10)
    ax.xaxis.tick_top()
    ax.tick_params(length=0, pad=9, colors="#19334b")
    ax.spines[:].set_visible(False)
    for y in np.arange(0.5, len(features), 1):
        ax.axhline(y, lw=2, color="white")
    for x in np.arange(0.5, len(results), 1):
        ax.axvline(x, lw=2, color="white")
    fig.text(0.055, 0.05, "− Baisse du score", color="#00666d", weight="bold")
    fig.text(0.27, 0.05, "+ Hausse du score", color="#ad3f1a", weight="bold")
    fig.text(0.95, 0.05, "Données synthétiques   /   Juillet 2026", ha="right", color="#485f72")
    fig.savefig(output, dpi=150)


def run(customer_id=None):
    torch.set_num_threads(1)
    history = pd.read_csv(ROOT / "data" / "raw" / "history.csv")
    explainer = GRUExplainer()
    results = []
    for key in [customer_id] if customer_id is not None else EXAMPLES:
        customer = history[history["customer_id"] == key]
        if customer.empty:
            raise ValueError(f"Client inconnu {key}.")
        result = explainer.explain(customer)
        display(result)
        results.append(result)

    if customer_id is None:
        output = {
            "method": "PermutationExplainer", "shap_version": shap.__version__,
            "seed": SEED, "permutations": PERMUTATIONS, "scale": "probability",
            "reference_ids": explainer.reference_ids, "months": MONTHS,
            "features": FEATURES, "explanations": results,
        }
        (DATA / "shap_explanations.json").write_text(
            json.dumps(output, allow_nan=False, indent=2) + "\n", encoding="utf-8"
        )
        figures = REPORTS / "figures"
        figures.mkdir(parents=True, exist_ok=True)
        plot_factors(results, figures / "contributions_shap.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer-id", help="Expliquer un client sans remplacer les quatre exemples")
    args = parser.parse_args()
    try:
        run(args.customer_id)
    except ValueError as error:
        parser.error(str(error))
