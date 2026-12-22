"""PostgreSQL du projet sous Windows, ou connexion à une instance locale fournie."""

import secrets
import socket
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

import psycopg
from dotenv import dotenv_values
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".local"
CLUSTER = LOCAL / "pgdata"
ENV = ROOT / ".env"
_start_lock = Lock()


def settings():
    if not ENV.exists():
        if (CLUSTER / "PG_VERSION").exists():
            raise RuntimeError("Restaurer le .env associé à la base locale existante.")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        # Création exclusive pour ne jamais écraser les paramètres du binôme.
        with ENV.open("x", encoding="utf-8") as output:
            output.write(f"TELECOM_PG_MODE=portable\nPGHOST=127.0.0.1\nPGPORT={port}\n"
                         f"PGDATABASE=postgres\nPGUSER=telecom\nPGPASSWORD={secrets.token_urlsafe(32)}\n")
    values = dotenv_values(ENV, interpolate=False)
    mode = values.get("TELECOM_PG_MODE", "external")
    if mode not in ("external", "portable") or values.get("PGHOST") not in ("127.0.0.1", "localhost"):
        raise ValueError("Choisir une base PostgreSQL locale dans .env.")
    keys = ["PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD"]
    if not all(values.get(k) for k in keys):
        raise ValueError("Les cinq paramètres PostgreSQL du .env sont obligatoires.")
    params = dict(host=values["PGHOST"], port=int(values["PGPORT"]), dbname=values["PGDATABASE"],
                  user=values["PGUSER"], password=values["PGPASSWORD"], connect_timeout=4)
    return mode, params


def _command(name, *args, check=True):
    import pgembed

    executable = Path(pgembed.__file__).parent / "pginstall" / "bin" / name
    # Le serveur Windows ne doit pas hériter des tubes de sortie du processus Python.
    output = subprocess.DEVNULL if "start" in args else subprocess.PIPE
    try:
        return subprocess.run(
            [str(executable), "-D", str(CLUSTER), *args], stdin=subprocess.DEVNULL,
            stdout=output, stderr=output, text=True, errors="replace", check=check, timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.CalledProcessError as exc:
        # Afficher le diagnostic avant la suppression du dossier temporaire de test.
        details = (exc.stderr or exc.stdout or "").strip()
        log = LOCAL / "postgres.log"
        if not details and log.is_file():
            lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
            details = "\n".join(lines[-4:])
        if not details:
            details = "Vérifier les droits du dossier et le port de PostgreSQL."
        raise RuntimeError(f"Échec de {name} (code {exc.returncode}). {details}") from exc


def start_database():
    """Démarrage idempotent. Une instance externe reste sous le contrôle de son propriétaire."""
    with _start_lock:
        mode, params = settings()
        if mode == "portable":
            LOCAL.mkdir(exist_ok=True)
            if not (CLUSTER / "PG_VERSION").exists():
                with NamedTemporaryFile("w", dir=LOCAL, delete_on_close=False) as password:
                    password.write(params["password"] + "\n")
                    password.close()
                    _command("initdb", "--encoding=UTF8", "--locale=C", "--auth=scram-sha-256",
                             "--username", params["user"], "--pwfile", password.name)
            if _command("pg_ctl", "status", check=False).returncode != 0:
                _command("pg_ctl", "-l", str(LOCAL / "postgres.log"), "-w", "-o",
                         f"-h 127.0.0.1 -p {params['port']}", "start")
        with connect(params) as conn:
            conn.execute("SELECT 1")
        return params


def connect(params):
    return psycopg.connect(**params, row_factory=dict_row)


def stop_database():
    if ENV.exists() and settings()[0] == "portable" and (CLUSTER / "PG_VERSION").exists():
        if _command("pg_ctl", "status", check=False).returncode == 0:
            _command("pg_ctl", "-m", "smart", "-w", "stop")


if __name__ == "__main__":
    stop_database()
