"""Contrôles des filtres, du lancement et des données de présentation."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app.launch import prerequisites
from app.services import WATCH, filtered, level
from app.views.decisions import local_time
from src.models.gru import ROOT


def test_display_boundaries():
    threshold = .19
    assert level(float("nan"), threshold) == "Indisponible"
    assert level(WATCH - .001, threshold) == "Faible"
    assert level(WATCH, threshold) == "Modéré"
    assert level(threshold, threshold) == "Élevé"


def test_filters_are_literal_and_composable():
    frame = pd.DataFrame({"customer_id": ["C00001", "C00002"], "contract": ["Mensuel"] * 2,
                          "risk": ["Élevé", "Modéré"], "outstanding_mad": [12, 0]})
    assert filtered(frame, " c0 ", "Mensuel", "Élevé", True).customer_id.tolist() == ["C00001"]
    assert filtered(frame, ".*").empty
    assert filtered(frame, risk="Modéré", arrears=True).empty


def test_local_date_filter_crosses_midnight():
    date = local_time({"recorded_at": "2026-06-15T23:30:00+00:00"})
    assert date.strftime("%Y-%m-%d %H:%M") == "2026-06-16 00:30"


def test_missing_files_do_not_start_server(tmp_path, capsys):
    assert not prerequisites(tmp_path)
    assert "model.pt" in capsys.readouterr().out


@pytest.mark.parametrize("missing", ["database", "model"])
def test_unavailable_service_hides_details(monkeypatch, missing):
    """Panne simulée, sans couper PostgreSQL ni déplacer le modèle."""
    from app import services

    def fail():
        raise RuntimeError("détail privé à masquer")

    services.backend.clear()
    monkeypatch.setattr(services, "open_backend", fail)
    monkeypatch.setattr("src.backend.current_model", fail if missing == "model" else lambda: object())
    monkeypatch.setattr("src.database.local.start_database", fail if missing == "database" else lambda: {})
    app = AppTest.from_file(str(ROOT / "app/main.py"), default_timeout=60).run()
    assert not app.exception
    assert len(app.error) == 1
    assert "privé" not in app.error[0].value
    assert ("PostgreSQL" if missing == "database" else "GRU") in app.error[0].value
