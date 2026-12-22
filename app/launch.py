"""Lanceur Windows, sans modification des paramètres du poste."""

import socket
import subprocess
import sys
import time
import webbrowser
from importlib.util import find_spec
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8501"


def prerequisites(root=ROOT):
    modules = ("streamlit", "plotly", "psycopg", "langgraph", "shap", "torch", "pgembed",
               "dotenv", "pandas", "numpy", "sklearn", "matplotlib")
    missing = [name for name in modules if find_spec(name) is None]
    if missing:
        print("Bibliothèques manquantes — " + ", ".join(missing))
        print("Installez les dépendances de requirements.txt dans .venv.")
        return False
    files = ["app/main.py", "config/offers.json", "data/processed/train.npz",
             "data/processed/preprocessor.joblib", "models/gru/model.pt", "models/gru/config.json",
             "models/gru/metadata.json", "models/gru/preprocessor.joblib"]
    if not (root / ".env").exists():
        files.append("data/raw/history.csv")
    absent = [name for name in files if not (root / name).is_file()]
    if absent:
        print("Fichiers à restaurer depuis la préparation du projet — " + ", ".join(absent))
        return False
    return True


def ready():
    try:
        with urlopen(URL + "/_stcore/health", timeout=1) as response:
            return response.read(32).strip() == b"ok"
    except (URLError, OSError):
        return False


def main():
    if not prerequisites():
        return 1
    if "--check" in sys.argv:
        print("Prérequis de Telecom Retention AI disponibles.")
        return 0
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", 8501))
        except OSError:
            if ready():
                print("Une application Streamlit est déjà ouverte sur " + URL)
                if "--no-browser" not in sys.argv:
                    webbrowser.open(URL)
                return 0
            print("Port 8501 indisponible. Fermez le service qui utilise ce port puis réessayez.")
            return 1
    print("Ouverture de Telecom Retention AI sur " + URL, flush=True)
    server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/main.py",
                               "--server.port=8501", "--server.address=127.0.0.1"], cwd=ROOT)
    try:
        for _ in range(90):
            if server.poll() is not None:
                print("Le serveur Streamlit n’a pas pu démarrer.")
                return 1
            if ready():
                print("Gardez cette fenêtre ouverte. Utilisez Ctrl+C pour arrêter le site.", flush=True)
                if "--no-browser" not in sys.argv:
                    webbrowser.open(URL)
                return server.wait()
            time.sleep(.35)
        print("Le serveur ne répond pas. Vérifiez les dépendances et le port 8501.")
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    raise SystemExit(main())
