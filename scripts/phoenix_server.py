"""Démarrer Phoenix uniquement sur ce poste, sans lire les réglages du projet."""

import os
import socket
import sys
from http.client import HTTPConnection, HTTPException
from pathlib import Path

HOST = "127.0.0.1"
HTTP_PORT = 6006
GRPC_PORT = 4317


def phoenix_ready():
    """Reconnaître Phoenix sans confondre un autre service HTTP avec lui."""
    connection = HTTPConnection(HOST, HTTP_PORT, timeout=2)
    try:
        connection.request("GET", "/healthz")
        with connection.getresponse() as response:
            return (response.status == 200 and bool(response.getheader("x-phoenix-server-version"))
                    and response.read(32).strip() == b"OK")
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def check_ports():
    """Vérifier les deux écoutes avant les migrations, sans arrêter de processus."""
    for port in (HTTP_PORT, GRPC_PORT):
        with socket.socket() as probe:
            try:
                probe.bind((HOST, port))
            except OSError as exc:
                raise SystemExit(
                    f"Port {HOST}:{port} indisponible. Si Phoenix démarre, attendez quelques "
                    f"secondes et réessayez. Sinon, vérifiez le port avec "
                    f"Get-NetTCPConnection -LocalPort {port} -State Listen"
                ) from exc


def main():
    if phoenix_ready():
        print(f"Phoenix est déjà ouvert sur http://{HOST}:{HTTP_PORT}")
        return
    check_ports()
    folder = Path(__file__).resolve().parents[1] / ".local" / "phoenix"
    folder.mkdir(parents=True, exist_ok=True)
    os.chdir(folder)
    for key in list(os.environ):
        if key.startswith(("PHOENIX_", "OTEL_", "ARIZE_", "LANGSMITH_", "LANGCHAIN_")):
            del os.environ[key]
    os.environ.update(
        PHOENIX_WORKING_DIR=str(folder), PHOENIX_HOST=HOST,
        PHOENIX_PORT=str(HTTP_PORT), PHOENIX_GRPC_PORT=str(GRPC_PORT),
        PHOENIX_ALLOW_EXTERNAL_RESOURCES="false", PHOENIX_TELEMETRY_ENABLED="false",
        PHOENIX_DISABLE_MODEL_COST_AUTO_UPDATE="true", PHOENIX_DISABLE_AGENT_ASSISTANT="true",
        PHOENIX_ENABLE_MCP_SERVER="false", PHOENIX_ENABLE_PROMETHEUS="false",
        PYTHON_DOTENV_DISABLED="1",
    )
    from phoenix.server.main import main as serve

    sys.argv = ["phoenix", "serve"]
    serve()


if __name__ == "__main__":
    main()
