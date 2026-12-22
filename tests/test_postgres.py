"""Intégration réelle sur un cluster PostgreSQL temporaire distinct du projet."""

import json
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest

from src.backend import new_request_id, open_backend
from src.business.policy import load_policy
from src.database import local
from src.database.setup import prepare_database
from src.models.gru import MODEL_DIR, ROOT


@pytest.fixture(scope="module")
def database():
    # Sous Windows, initdb peut s'exécuter avec moins de droits que pytest.
    # Hériter des droits du dossier temporaire de l'utilisateur, hors de pytest.
    parent = Path(tempfile.gettempdir()).resolve()
    folder = parent / f"telecom-pg-{uuid4().hex}"
    folder.mkdir(mode=0o777 if os.name == "nt" else 0o700)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(local, "LOCAL", folder)
        patch.setattr(local, "CLUSTER", folder / "pgdata")
        patch.setattr(local, "ENV", folder / ".env")
        try:
            yield local.start_database()
        finally:
            local.stop_database()
            if folder.resolve() == folder and folder.parent == parent:
                shutil.rmtree(folder)


pytestmark = pytest.mark.skipif(
    not (MODEL_DIR / "model.pt").exists() or not (ROOT / "data/raw/history.csv").exists(),
    reason="Générer les données et le modèle local avant l'intégration PostgreSQL.",
)


def test_import_readback_and_dashboard(database):
    api = open_backend()
    summary = api.dashboard()
    assert summary["customers"] == 5000 and summary["observations"] == 30000
    assert sum(row["customers"] for row in summary["contracts"]) == 5000
    assert len(summary["monthly"]) == 6
    assert prepare_database(database, load_policy(), import_missing=True) == {"customers": 0, "months": 0}
    assert api.search_customers("01650")[0]["customer_id"] == "C01650"
    assert api.search_customers("'", limit=10) == []
    assert api.search_customers("C0", contract="annual", limit=1, offset=2)[0]["contract_type"] == "annual"
    with pytest.raises(ValueError):
        api.search_customers(limit=-1)
    with pytest.raises(LookupError):
        api.get_history("C99999")
    assert api.get_history("C01650")[-1]["outstanding_mad"] == 86.80
    assert len(api.offers()["offers"]) == 2
    assert api.performance()["matches_loaded_model"]
    json.dumps([summary, api.get_customer("C01650"), api.performance()], allow_nan=False)


def test_gru_shap_and_idempotent_log(database):
    api = open_backend()
    key = "C01650"
    start = api.dashboard()["decisions"]
    prediction = api.predict(key)
    explanation = api.explain(key)
    assert abs(prediction["score"] - explanation["score"]) < 1e-6
    assert api.eligibility(key)[1]["eligible"] is False
    preview = api.recommend(key)
    assert preview["offer_id"] == "technical_support"
    assert api.dashboard()["decisions"] == start
    token = new_request_id()
    result = api.recommend(key, request_id=token)
    assert result["recorded"] and result["score"] == prediction["score"]
    assert result["offer_id"] == "technical_support"
    assert len(result["factors"]) == 10 and len(result["evaluated_rules"]) == 4
    assert result["recorded_at"] and "86,80" in result["justification"]
    assert api.recommend(key, request_id=token) == result
    assert api.dashboard()["decisions"] == start + 1
    assert api.get_decision(token) == api.decisions(key, limit=1)[0]
    with pytest.raises(ValueError):
        api.recommend("C02789", request_id=token)
    json.dumps(result, allow_nan=False)


def test_real_branches_and_concurrent_replay(database):
    api = open_backend()
    token = new_request_id()
    start = api.dashboard()["decisions"]
    with ThreadPoolExecutor(max_workers=2) as executor:
        rows = list(executor.map(lambda _: api.recommend("C02789", request_id=token), range(2)))
    assert rows[0] == rows[1] and rows[0]["offer_id"] == "discount"
    assert api.dashboard()["decisions"] == start + 1
    assert api.recommend("C00008")["action"] == "monitor"
    assert api.recommend("C00207")["reason"] == "no_eligible_offer"
    assert api.recommend("C99999", request_id=new_request_id())["action"] == "customer_not_found"
    with local.connect(database) as conn:
        conn.execute("INSERT INTO telecom.customers VALUES ('C99998')")
    incomplete = api.recommend("C99998", request_id=new_request_id())
    assert incomplete["reason"] == "invalid_history" and incomplete["recorded"]
    assert incomplete["score"] is None and incomplete["offer_id"] is None
    assert open_backend().get_decision(token)["offer_id"] == "discount"


def test_changed_balance_prevents_recording(database, monkeypatch):
    api = open_backend()
    token = new_request_id()
    original = api._repository.record

    def change_balance(decision, history):
        # Simuler une correction sur un client réservé au cluster temporaire du test.
        with local.connect(database) as conn:
            conn.execute("""UPDATE telecom.history SET outstanding_mad=1
                            WHERE customer_id='C02789' AND month_end='2026-06-30'""")
        return original(decision, history)

    monkeypatch.setattr(api._repository, "record", change_balance)
    try:
        result = api.recommend("C02789", request_id=token)
        assert not result["recorded"] and result["offer_id"] is None
        assert api.get_decision(token) is None
        assert api.recommend("C02789")["action"] == "human_review"
    finally:
        with local.connect(database) as conn:
            conn.execute("""UPDATE telecom.history SET outstanding_mad=0
                            WHERE customer_id='C02789' AND month_end='2026-06-30'""")


def test_server_stop_and_recovery(database):
    api = open_backend()
    before = api.dashboard()["decisions"]
    local.stop_database()
    try:
        result = api.recommend("C01650", request_id=new_request_id())
        assert not result["recorded"] and result["action"] is None and result["error"]
    finally:
        local.start_database()
    assert api.dashboard()["decisions"] == before


def test_streamlit_real_journey(database):
    """Les six vues partagent le vrai GRU et le cluster temporaire, jamais le journal de démo."""
    from streamlit.testing.v1 import AppTest
    from app.services import backend, portfolio

    def healthy():
        assert not page.exception and not page.error, (page.exception, page.error)

    def click(key):
        page.button(key=key).click().run()
        healthy()

    backend.clear()
    portfolio.clear()
    api = open_backend()
    before = api.dashboard()["decisions"]
    try:
        page = AppTest.from_file(str(ROOT / "app/main.py"), default_timeout=90).run()
        healthy()
        assert len(page.get("plotly_chart")) == 4
        click("rank_C01650")
        assert page.session_state.client == "C01650"
        assert page.session_state.prediction["score"] == api.predict("C01650")["score"]
        click("nav_1")
        page.text_input(key="search").input("c00207").run()
        healthy()
        assert page.dataframe[0].value["Client"].tolist() == ["C00207"]
        assert len(page.dataframe[1].value) == 6
        click("analyze")
        click("predict")
        assert page.session_state.client == "C00207"
        score = page.session_state.prediction["score"]
        explanation = page.session_state.explanation
        assert len(page.get("plotly_chart")) == 3
        assert abs(score - api.predict("C00207")["score"]) < 1e-6
        assert len(explanation["factors"]) == 10
        reconstructed = explanation["base_value"] + sum(f["contribution"] for f in explanation["factors"])
        assert abs(reconstructed - score) < 1e-6
        click("strategy")
        assert api.dashboard()["decisions"] == before
        click("run_agent")
        run = page.session_state.requests["C00207"]
        decision = api.get_decision(run["id"])
        assert decision["action"] == "human_review" and decision["offer_id"] is None
        assert decision["reason"] == "no_eligible_offer" and decision["score"] == score
        assert len(run["steps"]) == 7 and set(run["steps"].values()) == {"Terminée"}
        page.run()
        healthy()
        click("journal")
        page.text_input(key="log_client").input("C00207").run()
        healthy()
        assert page.dataframe[0].value.iloc[0]["Identifiant de décision"] == run["id"]
        assert len(page.get("download_button")) == 1
        from datetime import timedelta
        end = page.date_input(key="end").value
        page.date_input(key="start").set_value(end + timedelta(days=1)).run()
        assert page.warning and not page.dataframe
        page.date_input(key="start").set_value(end).run()
        assert page.dataframe[0].value.iloc[0]["Client"] == "C00207"
        click("nav_3")
        assert page.session_state.requests["C00207"]["id"] == run["id"]
        assert api.dashboard()["decisions"] == before + 1
        click("nav_5")
        assert len(page.get("plotly_chart")) == 5
        # Une nouvelle session vide n'émet aucune demande implicite.
        page = AppTest.from_file(str(ROOT / "app/main.py"), default_timeout=90).run()
        click("nav_3")
        assert api.dashboard()["decisions"] == before + 1
    finally:
        backend.clear()
        portfolio.clear()


def test_batch_and_trace_skip_incomplete_history(database):
    import pandas as pd
    from app.services import executed_step

    api = open_backend()
    first, second = "C01650", "C02789"
    histories = pd.DataFrame(api.get_history(first) + api.get_history(second)[:-1])
    scores = api._risk.predict_many(histories, batch_size=1)
    assert list(scores) == [first]
    assert scores[first] == pytest.approx(api.predict(first)["score"], abs=1e-6)
    with local.connect(database) as conn:
        conn.execute("INSERT INTO telecom.customers VALUES ('C99997') ON CONFLICT DO NOTHING")
    events = []
    decision = api.recommend("C99997", request_id=new_request_id(),
                             on_step=lambda node, update: events.append(executed_step(node, update)))
    assert decision["recorded"] and decision["offer_id"] is None
    assert events == [("lookup", "Terminée"), ("validate", "Interrompue"), ("journal", "Terminée")]
