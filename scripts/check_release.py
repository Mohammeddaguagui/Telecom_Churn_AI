"""Contrôler la sélection Git sans modifier l'index ni imprimer les secrets."""

import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = re.compile(
    r"(^|/)(?:\.env(?!\.example$)(?:\.|$)|\.local/|\.venv[^/]*/|__pycache__/|"
    r"\.phoenix/|\.streamlit/secrets\.toml|AGENTS\.md|MISSION_CLASSROOM\.md|"
    r"output/(?:etude|Revision_Telecom)|data/(?:raw|processed)/(?!\.gitkeep)|"
    r"^models/(?!\.gitkeep)|traces/)|\.(?:zip|log|sqlite\w*|db|jsonl|ndjson|pem|key|pt|joblib)$", re.I)
SECRET = re.compile(
    rb"""postgres(?:ql)?://\S+|(?:pgpassword|api_key|access_token|password)\s*[=:]\s*["']?[a-zA-Z0-9_/+=-]{10,}"""
    rb"""|BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9_-]{25,}|gh[pousr]_\w{20,}|AKIA[A-Z0-9]{16}""", re.I)


def files():
    data = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT)
    return set(data.decode("utf-8").strip("\0").split("\0"))


def check():
    selected = files()
    problems = set()
    for name in selected:
        path = ROOT / name
        if PRIVATE.search(name) or not path.is_file():
            problems.add(name)
            continue
        if path.suffix == ".pptx":
            with ZipFile(path) as deck:
                content = b"\n".join(deck.read(k) for k in deck.namelist() if k.endswith((".xml", ".rels")))
        else:
            content = path.read_bytes()
        if SECRET.search(content):
            problems.add(name)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for url in re.findall(r"\]\(([^)]+)\)", readme):
        if not url.startswith(("http", "#")) and url.split("#")[0] not in selected:
            problems.add(url)
    images = set(re.findall(r"!\[.*?\]\((reports/captures/[^)]+\.png)\)", readme))
    if len(images & selected) < 2:
        problems.add("README.md")
    problems.update({"requirements.txt", "config/offers.json", ".env.example", "app/main.py",
                     "src/backend.py", "scripts/rebuild.py", "tests/test_postgres.py"} - selected)
    if problems:
        raise SystemExit("Éléments à vérifier — " + ", ".join(sorted(problems)))
    print(f"{len(selected)} fichiers candidats, {len(images)} captures intégrées. "
          "Liens locaux présents. Aucun motif sensible détecté par ce contrôle indicatif.")


if __name__ == "__main__":
    check()
