"""Vérifications de l'environnement local, sans données ni modèle."""

import importlib
import sys
from pathlib import Path

import pytest


def test_project_venv():
    project = Path(__file__).resolve().parents[1]
    assert Path(sys.prefix).resolve() == (project / ".venv").resolve()
    assert sys.prefix != sys.base_prefix
    print(f"Python {sys.version.split()[0]} — {sys.executable}")


@pytest.mark.parametrize(
    "module_name", ["numpy", "pandas", "matplotlib", "seaborn", "sklearn", "pytest"]
)
def test_dependency(module_name):
    module = importlib.import_module(module_name)
    assert Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    print(f"{module_name} {module.__version__}")
