"""Oracles fixés par le cahier des charges, sans lecture des cibles de juillet."""

from copy import deepcopy
from hashlib import sha256
import json

from src.data.schema import MONTHS

FIELDS = ("tenure_months", "outstanding_mad", "recent_promotion", "technical_incidents")
# Cas, dossier, valeurs de juin, action, offre, motif. Ces attentes ne sont
# jamais transmises au graphe. Le catalogue complet sert de référence commune.
CASES = [
    ("01", "C01650", (29, 86.80, 0, 2), "recommend_offer", "technical_support", "eligible"),
    ("02", "C02789", (74, 0, 0, 0), "recommend_offer", "discount", "eligible"),
    ("03", "C00207", (83, 41.78, 0, 1), "human_review", None, "no_eligible_offer"),
    ("04", "C00008", (9, 0, 1, 0), "monitor", None, "low_risk"),
    ("05", "C99999", None, "customer_not_found", None, "missing_customer"),
    ("06", "C90006", None, "human_review", None, "invalid_history"),
    ("07", "C90007", (11, 0, 0, 1), "human_review", None, "no_eligible_offer"),
    ("08", "C90008", (12, 0, 0, 1), "recommend_offer", "discount", "eligible"),
    ("09", "C90009", (24, 0, 1, 1), "human_review", None, "no_eligible_offer"),
    ("10", "C90010", (24, 0, 0, 2), "recommend_offer", "technical_support", "eligible"),
    ("11", "C90011", (24, 0.01, 0, 1), "human_review", None, "no_eligible_offer"),
    ("12", "C01650", (29, 86.80, 0, 2), "human_review", None, "invalid_explanation"),
]


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def fingerprint(value):
    return sha256(canonical(value).encode()).hexdigest()


def cases():
    for number, key, june, action, offer, reason in CASES:
        source = "fixture" if "06" <= number <= "11" else "PostgreSQL"
        yield {
            "input": {"case": number, "customer_id": key, "source": source,
                      "months": {"05": 0, "06": 5}.get(number, 6),
                      "june": dict(zip(FIELDS, june, strict=True)) if june else {},
                      "alter_shap": number == "12"},
            "output": {"action": action, "offer_id": offer, "reason": reason},
        }


def fixture(inputs):
    """Profil de test fixe en mémoire, sans substitution du score ni de SHAP."""
    key, june = inputs["customer_id"], inputs["june"]
    records = []
    for index, month in enumerate(MONTHS[:inputs["months"]]):
        records.append(dict(
            customer_id=key, month_end=month, monthly_fee_mad=249.0, contract_type="monthly",
            internet_gb=[82., 74., 60., 43., 23., 6.][index],
            call_minutes=[145, 132, 97, 61, 40, 22][index], complaints=[0, 0, 1, 1, 2, 3][index],
            tenure_months=june.get("tenure_months", 24) - 5 + index,
            outstanding_mad=june["outstanding_mad"] if index == 5 else 0.,
            recent_promotion=june["recent_promotion"] if index == 5 else 0,
            technical_incidents=june["technical_incidents"] if index == 5 else 0,
            payment_delay_days=1 if index == 5 and june["outstanding_mad"] else 0,
        ))
    return {"customer_id": key, "history": records, "current": records[-1] if len(records) == 6 else None}


class FixtureRepository:
    def __init__(self, inputs):
        self.data = fixture(inputs)

    def customer(self, key):
        if self.data["customer_id"] != key:
            raise ValueError("Identifiant de fixture inattendu.")
        return deepcopy(self.data)


class InconsistentExplanation:
    """Le GRU et SHAP tournent réellement. Seul le score retourné par SHAP change."""

    def __init__(self, risk):
        self.version, self.threshold = risk.version, risk.threshold
        self.predict = risk.predict
        self._explain = risk.explain

    def explain(self, history):
        result = self._explain(history)
        return {**result, "score": (result["score"] + 0.25) % 1.0}


def variant(policy, version):
    if version not in ("A", "B"):
        raise ValueError("Version A ou B attendue.")
    selected = deepcopy(policy)
    if version == "A":
        selected["offers"] = [o for o in selected["offers"] if o["offer_id"] == "discount"]
    return selected
