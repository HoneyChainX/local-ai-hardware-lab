"""M2 controlled-runtime integration tests. These NEVER acquire benchmark data."""

import socket
import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def loopback_only(monkeypatch):
    attempts = []
    original = socket.socket

    def denied(*args, **kwargs):
        attempts.append("external_or_dns")
        raise AssertionError("external networking/DNS forbidden in M2 integration tests")

    class LocalSocket(original):
        def connect(self, address):
            if not isinstance(address, tuple) or address[0] != "127.0.0.1":
                return denied()
            return super().connect(address)

        def connect_ex(self, address):
            if not isinstance(address, tuple) or address[0] != "127.0.0.1":
                return denied()
            return super().connect_ex(address)

        def bind(self, address):
            if not isinstance(address, tuple) or address[0] != "127.0.0.1":
                return denied()
            return super().bind(address)

        sendto = denied

    monkeypatch.setattr(socket, "socket", LocalSocket)
    for name in ("getaddrinfo", "gethostbyname", "gethostbyname_ex"):
        monkeypatch.setattr(socket, name, denied)
    yield
    assert attempts == []


@pytest.fixture
def runtime_files(tmp_path):
    # An explicitly test-only protocol double, never a model/executable download.
    source = Path(__file__).with_name("runtime_fixture.py").read_text()
    binary = tmp_path / "PRIVATE-binary-canary"
    binary.write_text(f"#!{Path(sys.executable).resolve()}\n" + source)
    binary.chmod(0o700)
    return binary, tmp_path / "PRIVATE-model-canary.gguf"
