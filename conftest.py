"""Isoler les fichiers de pytest entre sessions Windows normales et élevées."""

import os
import sys
import tempfile
from pathlib import Path


def _configure_test_paths():
    profile = "standard"
    if sys.platform == "win32":
        import ctypes

        if ctypes.windll.shell32.IsUserAnAdmin():
            profile = "admin"
        # Un lien pytest-current créé par un autre mode peut être inaccessible.
        root = Path(tempfile.gettempdir()) / f"telecom-churn-pytest-{profile}"
        root.mkdir(exist_ok=True)
        os.environ.setdefault("PYTEST_DEBUG_TEMPROOT", str(root))
    os.environ["TELECOM_TEST_PROFILE"] = profile


_configure_test_paths()
