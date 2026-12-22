"""Capturer la démo dans Chrome et un PostgreSQL temporaire propres à ce script."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from src.database import local

DEST = local.ROOT / "reports/captures"


def isolate(folder):
    local.LOCAL = folder
    local.CLUSTER = folder / "pgdata"
    local.ENV = folder / ".env"


def serve(folder, port):
    from streamlit.web.cli import main

    isolate(folder)
    sys.argv = ["streamlit", "run", "app/main.py", f"--server.port={port}",
                "--server.address=127.0.0.1", "--server.headless=true"]
    main()


def screenshots(port, params):
    from playwright.sync_api import expect, sync_playwright

    def count():
        with local.connect(params) as conn:
            return conn.execute("SELECT count(*) AS n FROM telecom.decisions").fetchone()["n"]

    with sync_playwright() as runner:
        browser = runner.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 970}, locale="fr-FR",
                                device_scale_factor=1.25)
        page.set_default_timeout(90000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def click(label):
            page.get_by_role("button", name=label, exact=True).first.click()

        def snap(name, panel=None):
            page.mouse.move(1, 1)
            if panel is None:
                page.locator("main").evaluate("node => node.scrollTop = 0")
            page.wait_for_timeout(550)
            target = page.locator(".st-key-panel_" + panel) if panel else page
            expect(page.locator('[data-testid="stException"]')).to_have_count(0)
            target.screenshot(path=DEST / (name + ".png"), animations="disabled")
            if errors:
                raise RuntimeError(errors)
            print(name, flush=True)

        page.goto(f"http://127.0.0.1:{port}")
        page.locator(".st-key-rank_C01650").wait_for()
        if count() != 0:
            raise RuntimeError("La base de démonstration doit être vide.")
        for index, cid in enumerate(("C02789", "C01650", "C00207"), 1):
            click("Portefeuille clients")
            field = page.get_by_placeholder("Ex. C02789")
            field.fill(cid)
            field.press("Enter")
            page.get_by_text("Fiche client · " + cid, exact=True).wait_for()
            if index == 1:
                snap("portefeuille")
            click("Analyser ce client")
            page.get_by_text("Client " + cid, exact=True).first.wait_for()
            page.get_by_text("Pourquoi ce client présente-t-il ce niveau de risque ?").wait_for()
            expect(page.locator(".js-plotly-plot")).to_have_count(3, timeout=60000)
            if index == 2:
                snap("analyse")
                snap("shap", "shap")
            click("Obtenir une stratégie de rétention")
            page.get_by_text("Aperçu des règles actuelles.", exact=False).wait_for()
            page.get_by_text("Client " + cid, exact=True).first.wait_for()
            if index == 3:
                snap("agent")
            click("Lancer l'agent de rétention")
            page.get_by_text("Décision enregistrée dans PostgreSQL.", exact=False).wait_for()
            page.locator(".st-key-panel_strategy").get_by_text(cid, exact=True).wait_for()
            if index == 1:
                snap("etapes", "steps")
            snap("decision-" + cid, "strategy")
            if count() != index:
                raise RuntimeError("Nombre de décisions inattendu.")
        page.reload()
        page.locator(".st-key-rank_C01650").wait_for()
        expect(page.locator(".js-plotly-plot")).to_have_count(4, timeout=60000)
        snap("tableau-de-bord")
        click("Historique des décisions")
        page.get_by_text("Détail de la décision", exact=True).wait_for()
        snap("historique")
        click("Performances IA")
        expect(page.locator(".js-plotly-plot")).to_have_count(5, timeout=60000)
        snap("performances")
        if count() != 3:
            raise RuntimeError("Un rafraîchissement a modifié le journal.")
        page.close()
        browser.close()


def capture():
    DEST.mkdir(exist_ok=True)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    # Un dossier spécifique hérite des droits du répertoire temporaire de Windows.
    root = Path(tempfile.gettempdir()).resolve()
    folder = root / ("telecom-demo-" + uuid4().hex)
    folder.mkdir(mode=0o777 if os.name == "nt" else 0o700)
    isolate(folder)
    process = None
    try:
        params = local.start_database()
        process = subprocess.Popen([sys.executable, "-m", "scripts.capture_demo", "--isolated",
                                    str(folder), str(port)], cwd=local.ROOT)
        for _ in range(120):
            if process.poll() is not None:
                raise RuntimeError("Démarrage de Streamlit impossible.")
            try:
                with urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=1) as status:
                    if status.read().strip() == b"ok":
                        break
            except OSError:
                time.sleep(.25)
        screenshots(port, params)
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            process.wait()
        local.stop_database()
        if folder.resolve() == folder and folder.parent == root and folder.name.startswith("telecom-demo-"):
            import shutil
            shutil.rmtree(folder)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--isolated":
        serve(Path(sys.argv[2]), int(sys.argv[3]))
    else:
        capture()
