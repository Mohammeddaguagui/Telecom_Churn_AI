"""Tests métier et graphe LangGraph réel avec scores et dépôt simulés."""

from unittest.mock import Mock

import psycopg
import pytest

from src.backend import Backend, new_request_id
from src.business.policy import evaluate_offers, load_policy
from src.data.simulate import simulate


@pytest.mark.parametrize("changes,expected", [
    ({}, True),
    ({"tenure_months": 11}, False),
    ({"tenure_months": 13}, True),
    ({"payment_delay_days": 30}, True),
    ({"outstanding_mad": 0.01}, False),
    ({"recent_promotion": 1}, False),
    ({"recent_promotion": None}, False),
    ({"tenure_months": float("nan")}, False),
    ({"outstanding_mad": -1}, False),
    ({"recent_promotion": "0"}, False),
])
def test_discount_boundaries(changes, expected):
    current = {"tenure_months": 12, "outstanding_mad": 0, "recent_promotion": 0,
               "technical_incidents": 1, **changes}
    technical, discount = evaluate_offers(load_policy(), current)
    assert not technical["eligible"]
    assert discount["eligible"] is expected


def test_unknown_is_not_approval():
    for offer in evaluate_offers(load_policy(), {}):
        assert not offer["eligible"]
        assert all(rule["status"] == "unknown" for rule in offer["rules"])


@pytest.fixture
def simulated():
    history, _ = simulate(1)
    history["tenure_months"] = range(7, 13)
    history["outstanding_mad"] = 0
    history["technical_incidents"] = 0
    history["recent_promotion"] = 0
    rows = history.to_dict("records")
    repo = Mock()
    repo.customer.return_value = {"customer_id": "C00001", "history": rows, "current": rows[-1]}
    repo.decision.return_value = None
    risk = Mock(version="demo", threshold=0.25)
    risk.predict.return_value = {"score": 0.25}
    risk.explain.return_value = {"score": 0.25, "base_value": 0.1,
                                 "factors": [{"feature": "complaints", "contribution": 0.15}]}
    return Backend(repo, risk, load_policy()), repo, risk


def test_threshold_offer_and_refusal(simulated):
    api, repo, _ = simulated
    result = api.recommend("c00001")
    assert result["offer_id"] == "discount" and not result["recorded"]
    repo.customer.return_value["current"]["outstanding_mad"] = 20
    result = api.recommend("C00001")
    assert result["action"] == "human_review" and result["offer_id"] is None
    assert result["reason"] == "no_eligible_offer"
    repo.customer.return_value["current"]["technical_incidents"] = 2
    assert api.recommend("C00001")["offer_id"] == "technical_support"
    repo.record.assert_not_called()


def test_low_risk_does_not_grant_eligible_discount(simulated):
    api, repo, risk = simulated
    risk.predict.return_value["score"] = 0.24
    risk.explain.return_value["score"] = 0.24
    result = api.recommend("C00001")
    assert result["action"] == "monitor" and result["offer_id"] is None
    assert len(result["evaluated_rules"]) == 4


def test_unknown_and_incomplete(simulated):
    api, repo, risk = simulated
    repo.customer.return_value["history"].pop()
    result = api.recommend("C00001")
    assert result["reason"] == "invalid_history"
    assert result["score"] is None and result["offer_id"] is None
    repo.customer.return_value = None
    assert api.recommend("C99999")["action"] == "customer_not_found"
    risk.predict.assert_not_called()
    risk.explain.assert_not_called()


def test_inconsistent_explanation(simulated):
    api, _, risk = simulated
    risk.explain.return_value["score"] = 0.8
    result = api.recommend("C00001")
    assert result["action"] == "human_review"
    assert result["reason"] == "invalid_explanation" and not result["offer_id"]


def test_database_unavailable(simulated):
    api, repo, _ = simulated
    repo.record.side_effect = psycopg.OperationalError("indisponible")
    result = api.recommend("C00001", request_id=new_request_id())
    assert not result["recorded"] and result["recorded_at"] is None
    assert "non confirmée" in result["error"]
    repo.customer.side_effect = psycopg.OperationalError("indisponible")
    result = api.recommend("C00001")
    assert not result["recorded"] and result["action"] is None
