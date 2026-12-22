"""Contrôle facultatif dans un Chrome isolé. Exécuter après le lancement de Streamlit."""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

OUTPUT = Path(__file__).resolve().parents[1] / ".local" / "verification"


def check(width):
    OUTPUT.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as runner:
        browser = runner.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": width, "height": 840}, locale="fr-FR")
        page.set_default_timeout(90000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def capture(name, charts=0):
            if charts:
                expect(page.locator('[data-testid="stPlotlyChart"] .js-plotly-plot')).to_have_count(
                    charts, timeout=90000)
            expect(page.locator('[data-testid="stException"]')).to_have_count(0)
            expect(page.locator('[data-testid="stAlertContainer"]')).to_have_count(0)
            assert page.locator("body").evaluate("el => el.scrollWidth") <= width
            page.screenshot(path=OUTPUT / f"{width}-{name}.png", animations="disabled")
            assert not errors, errors
            print(name, "OK", flush=True)

        def click(label):
            page.get_by_role("button", name=label, exact=True).first.click()

        page.goto("http://127.0.0.1:8501")
        page.locator(".identity img").wait_for()
        expect(page.locator(".ki img")).to_have_count(4, timeout=90000)
        capture("tableau-de-bord", 4)
        click("Portefeuille clients")
        search = page.get_by_placeholder("Ex. C02789")
        search.fill("C00207")
        search.press("Enter")
        page.get_by_text("Fiche client · C00207", exact=True).wait_for()
        capture("portefeuille", 1)
        click("Analyser ce client")
        page.get_by_text("Pourquoi ce client présente-t-il ce niveau de risque ?").wait_for()
        capture("analyse", 3)
        click("Obtenir une stratégie de rétention")
        page.get_by_text("Offres commerciales", exact=True).wait_for()
        expect(page.get_by_text("Non éligible", exact=True)).to_have_count(2)
        capture("agent")
        # Aucune écriture dans la base de démonstration.
        click("Historique des décisions")
        page.locator(".page-title h1").filter(has_text="Historique des décisions").wait_for()
        empty = page.get_by_text("Aucune décision enregistrée", exact=True)
        detail = page.get_by_text("Détail de la décision", exact=True)
        empty.or_(detail).first.wait_for()
        capture("historique")
        if detail.is_visible():
            with page.expect_download() as response:
                click("Exporter en CSV")
            assert "Identifiant de décision" in response.value.path().read_text(encoding="utf-8-sig")
        click("Performances IA")
        page.get_by_text("Architecture du modèle", exact=True).wait_for()
        capture("performances", 5)
        page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=1366)
    check(parser.parse_args().width)
