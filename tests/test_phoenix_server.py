"""Contrôles du lanceur local sans dépendre d'un serveur Phoenix actif."""

import socket
from unittest.mock import MagicMock

import pytest

from scripts import phoenix_server as server


@pytest.mark.parametrize("version", ["23.2.0", None])
def test_identify_phoenix(monkeypatch, version, capsys):
    client = MagicMock()
    response = client.getresponse.return_value.__enter__.return_value
    response.status = 200
    response.read.return_value = b"OK"
    response.getheader.return_value = version
    monkeypatch.setattr(server, "HTTPConnection", lambda *args, **kwargs: client)
    if version:
        monkeypatch.setattr(server, "check_ports", lambda: pytest.fail("Second démarrage"))
        server.main()
        assert "http://127.0.0.1:6006" in capsys.readouterr().out
    else:
        assert not server.phoenix_ready()
    client.request.assert_called_once_with("GET", "/healthz")
    response.getheader.assert_called_once_with("x-phoenix-server-version")
    client.close.assert_called_once()


@pytest.mark.parametrize("busy", ["HTTP_PORT", "GRPC_PORT"])
def test_port_conflict(monkeypatch, busy):
    monkeypatch.setattr(server, "HTTP_PORT", 0)
    monkeypatch.setattr(server, "GRPC_PORT", 0)
    server.check_ports()
    with socket.socket() as other:
        other.bind((server.HOST, 0))
        other.listen()
        port = other.getsockname()[1]
        monkeypatch.setattr(server, busy, port)
        with pytest.raises(SystemExit, match=f"127.0.0.1:{port} indisponible"):
            server.check_ports()
        assert other.getsockname()[1] == port
