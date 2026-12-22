"""Reconstruire les artefacts d'un clone vierge sous Windows, sans écraser une démo."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (
    ("src.data.pipeline",),
    ("src.models.train", "--smoke"),
    ("src.models.train",),
    ("src.models.predict",),
    ("src.evaluation.evaluate",),
    ("src.explainability.explain",),
    ("scripts.verify_delivery",),
    ("app.launch", "--check"),
)


def rebuild(root=ROOT):
    for path in ("models/gru", "data/raw/history.csv", "data/raw/targets.csv",
                 "data/processed/train.npz", ".env", ".local/pgdata"):
        if (root / path).exists():
            raise SystemExit(f"{path} existe déjà. Utiliser un clone vierge pour reconstruire.")
    for step in STEPS:
        print("Etape", *step, flush=True)
        subprocess.run([sys.executable, "-m", *step], cwd=root, check=True)


if __name__ == "__main__":
    rebuild()
