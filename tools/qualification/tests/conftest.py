"""Offline qualification contract tests. No acquisition/build/real benchmark may run."""

import socket
import subprocess

import pytest


@pytest.fixture(autouse=True)
def offline_only(monkeypatch):
    attempts = []

    def denied(*args, **kwargs):
        attempts.append("forbidden")
        raise AssertionError("qualification unit tests cannot use networks or processes")

    for name in ("socket", "getaddrinfo", "gethostbyname", "create_connection"):
        monkeypatch.setattr(socket, name, denied)
    monkeypatch.setattr(subprocess, "Popen", denied)
    yield
    assert attempts == []
