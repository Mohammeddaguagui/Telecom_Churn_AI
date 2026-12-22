"""Règles commerciales simulées. L'ordre du catalogue fixe la priorité."""

import json
import math
import operator
from numbers import Real
from pathlib import Path

from src.data.schema import BOUNDS

CATALOG = Path(__file__).resolve().parents[2] / "config" / "offers.json"
OPERATORS = {">=": operator.ge, "==": operator.eq}


def load_policy(path=CATALOG):
    policy = json.loads(path.read_text(encoding="utf-8"))
    offers = policy["offers"]
    if not policy["version"] or not offers or len({o["offer_id"] for o in offers}) != len(offers):
        raise ValueError("Catalogue vide, sans version ou avec des doublons.")
    for offer in offers:
        rules = offer["rules"]
        if not rules or len({r["rule_id"] for r in rules}) != len(rules):
            raise ValueError("Règles absentes ou dupliquées.")
        for rule in rules:
            if rule["field"] not in BOUNDS or rule["operator"] not in OPERATORS:
                raise ValueError("Règle non prise en charge.")
    return policy


def check_rule(rule, current):
    value = current.get(rule["field"])
    low, high = BOUNDS[rule["field"]]
    valid = (isinstance(value, Real) and not isinstance(value, bool)
             and math.isfinite(value) and low <= value <= high)
    if rule["field"] in {"recent_promotion", "tenure_months", "technical_incidents"}:
        valid = valid and float(value).is_integer()
    if not valid:
        return None, "unknown"
    passed = OPERATORS[rule["operator"]](value, rule["value"])
    return float(value), "passed" if passed else "failed"


def evaluate_offer(offer, current):
    """Un appel par offre, avec les données brutes du mois de référence."""
    checks = []
    for rule in offer["rules"]:
        observed, status = check_rule(rule, current)
        checks.append({**rule, "offer_id": offer["offer_id"], "observed": observed,
                       "status": status})
    return {"offer_id": offer["offer_id"], "label": offer["label"],
            "eligible": bool(checks) and all(r["status"] == "passed" for r in checks),
            "rules": checks}


def evaluate_offers(policy, current):
    return [evaluate_offer(offer, current) for offer in policy["offers"]]


def refusal_reasons(rules):
    reasons = []
    for rule in rules:
        value = rule["observed"]
        if rule["status"] == "passed":
            continue
        if value is None:
            reasons.append(f"donnée manquante pour « {rule['label']} »")
        elif rule["field"] == "outstanding_mad":
            reasons.append(f"impayé de {value:.2f} MAD".replace(".", ","))
        elif rule["field"] == "tenure_months":
            reasons.append(f"ancienneté de {int(value)} mois")
        elif rule["field"] == "recent_promotion":
            reasons.append("promotion récente")
        else:
            reasons.append(f"incidents du dernier mois ({int(value)}) sous le minimum de {rule['value']}")
    return ", ".join(reasons)
