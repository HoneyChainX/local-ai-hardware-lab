"""All agent tests are offline, including error paths. Doubles never become datasets."""

import socket
import subprocess

import pytest


@pytest.fixture(autouse=True)
def forbid_network_and_processes(monkeypatch):
    attempts = []

    def forbidden(*args, **kwargs):
        attempts.append("forbidden_operation")
        raise AssertionError("M1 must not open sockets, resolve DNS, or launch processes")

    for name in ("socket", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "create_connection"):
        monkeypatch.setattr(socket, name, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    yield
    # Catch swallowed operations as well as uncaught failures.
    assert attempts == []
