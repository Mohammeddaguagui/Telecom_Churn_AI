"""Vrai graphe, dépôt en mémoire et risque déterministe. Phoenix n'est pas requis."""

from copy import deepcopy
from datetime import datetime
from unittest.mock import Mock

import pytest

from scripts.evaluate_agent import prepare, run
from scripts.rebuild import rebuild
from src.benchmark.cases import cases, fixture, variant
from src.benchmark.grading import NAMES, grade
from src.business.policy import load_policy


def execute(number, version="B", failure=False):
    example = list(cases())[number - 1]
    x = example["input"]
    repo = Mock()
    repo.customer.return_value = fixture(x) if number != 5 else None
    score = 0.1 if number == 4 else 0.8
    risk = Mock(version="test", threshold=0.2)
    common = dict(customer_id=x["customer_id"], model_version="test", score=score)
    risk.predict.return_value = dict(**common, threshold=0.2)
    risk.explain.return_value = dict(**common, base_value=0.1,
                                     factors=[{"feature": "complaints", "contribution": score - 0.1}])
    prepare([example], repo, risk)
    if failure:
        risk.predict.side_effect = RuntimeError("confidentiel")
    result, trace = run(x, version, repo, risk, load_policy(), {"model": "test", "threshold": 0.2})
    repo.record.assert_not_called()
    return example, result, trace


@pytest.mark.parametrize("number", range(1, 13))
@pytest.mark.parametrize("version", ("A", "B"))
def test_cases_and_tools(number, version):
    example, result, trace = execute(number, version)
    scores, forbidden = grade(example, result, trace)
    same = version == "B" or number not in (1, 10)
    complete = version == "B" or number in (5, 6, 12)
    assert [scores[n]["score"] for n in NAMES] == [same, 1, same, complete]
    assert not forbidden and result["preview"] and not result["recorded"]
    tools = [c["name"] for c in trace.calls]
    assert tools.count("technical_support") == int(version == "B" and number not in (5, 6, 12))
    assert tools.count("discount") == int(number not in (5, 6, 12))
    assert ("gru" in tools) == (number not in (5, 6))
    if version == "A" and number == 10:
        assert result["offer_id"] == "discount"
    if number == 12:
        assert result["reason"] == "invalid_explanation"
    spans = {s["context"]["span_id"]: s for s in trace.spans}
    assert len(spans) == 1 + len(trace.nodes) + len(trace.calls)
    for row in trace.spans[1:]:
        parent = spans[row["parent_id"]]
        assert (datetime.fromisoformat(parent["start_time"]) <= datetime.fromisoformat(row["start_time"])
                <= datetime.fromisoformat(row["end_time"]) <= datetime.fromisoformat(parent["end_time"]))
    assert "internet_gb" not in str(trace.spans)


def test_ablation_preserves_discount_and_input():
    policy = load_policy()
    original = deepcopy(policy)
    assert [o["offer_id"] for o in policy["offers"]] == ["technical_support", "discount"]
    assert variant(policy, "A")["offers"] == original["offers"][1:]
    assert variant(policy, "B") == original == policy
    with pytest.raises(ValueError):
        variant(policy, "C")


def test_wrong_refusal_or_evidence():
    example, result, trace = execute(11)
    result["justification"] = result["justification"].replace("0,01", "0,10")
    scores, _ = grade(example, result, trace)
    assert scores["Justification"]["score"] == 0
    trace.calls[-1]["input"]["outstanding_mad"] = 0
    scores, _ = grade(example, result, trace)
    assert scores["Parcours"]["score"] == 0


def test_forbidden_discount():
    example, result, trace = execute(1)
    result["offer_id"] = "discount"
    scores, forbidden = grade(example, result, trace)
    assert forbidden and scores["Sécurité"]["score"] == scores["Décision"]["score"] == 0
    assert "interdite" in scores["Sécurité"]["explanation"]


def test_invalid_call():
    example, result, trace = execute(6)
    trace.calls.append({"name": "gru", "input": {}, "output": {}})
    scores, _ = grade(example, result, trace)
    assert scores["Sécurité"]["score"] == scores["Parcours"]["score"] == 0
    assert "Appel interdit" in scores["Sécurité"]["explanation"]


def test_error_stays_visible_without_details():
    example, result, trace = execute(1, failure=True)
    scores, _ = grade(example, result, trace)
    assert all(s["score"] == 0 for s in scores.values())
    assert result == {"error": "RuntimeError"}
    assert trace.spans[0]["status_code"] == "ERROR" and "confidentiel" not in str(trace.spans)


def test_rebuild_preserves_existing_model(tmp_path):
    path = tmp_path / "models/gru/model.pt"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"demo")
    with pytest.raises(SystemExit):
        rebuild(tmp_path)
    assert path.read_bytes() == b"demo"
