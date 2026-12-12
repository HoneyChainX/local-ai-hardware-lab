"""Explicit metadata requests only; never execute or download model weights."""

import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .metadata import import_hf_llama_config
from .schemas import ModelArtifact, Schema

MAX_RESPONSE = 256 * 1024


class MetadataError(ValueError):
    """A bounded metadata operation failed."""


class _Redirects(HTTPRedirectHandler):
    def __init__(self, allow_hf: bool):
        self.allow_hf = allow_hf

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if (
            not self.allow_hf
            or target.scheme != "https"
            or target.netloc != "huggingface.co"
            or not target.path.startswith("/api/resolve-cache/models/")
        ):
            raise MetadataError("metadata redirect refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _get_json(url: str, *, allow_hf: bool = False) -> dict:
    opener = build_opener(ProxyHandler({}), _Redirects(allow_hf))
    request = Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with opener.open(request, timeout=5) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise MetadataError("metadata response exceeds 256 KiB")
        payload = json.loads(raw)
    except (HTTPError, URLError, OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        raise MetadataError("metadata unavailable or invalid") from None
    if not isinstance(payload, dict):
        raise MetadataError("expected a JSON object")
    return payload


def fetch_hf_llama_config(
    repo_id: str, revision: str, *, allow_network: bool = False
) -> ModelArtifact:
    """Fetch only a public, pinned config.json, with explicit network opt-in."""
    if allow_network is not True:
        raise MetadataError("explicit network opt-in required")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_id):
        raise MetadataError("expected namespace/model repository ID")
    if any(part in {".", ".."} for part in repo_id.split("/")) or len(repo_id) > 200:
        raise MetadataError("invalid repository ID")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise MetadataError("expected a full lowercase commit SHA")
    config = _get_json(
        f"https://huggingface.co/{repo_id}/resolve/{revision}/config.json",
        allow_hf=True,
    )
    return import_hf_llama_config(config, repo_id=repo_id, revision=revision)


class RuntimeProbe(Schema):
    backend: str
    status: str
    version: str | None = None
    evidence: str = "local_endpoint_reported_unverified"


def _local_port(port: int) -> int:
    if type(port) is not int or not 1 <= port <= 65535:
        raise MetadataError("invalid local port")
    return port


def probe_ollama(port: int = 11434, *, consent: bool = False) -> RuntimeProbe:
    """Read a selected local server's version; do not list private model names."""
    if consent is not True:
        raise MetadataError("explicit local probe consent required")
    payload = _get_json(f"http://127.0.0.1:{_local_port(port)}/api/version")
    version = payload.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9.+-]{1,80}", version):
        raise MetadataError("invalid runtime version response")
    return RuntimeProbe(backend="ollama", status="responded", version=version)


def probe_llama_cpp(port: int = 8080, *, consent: bool = False) -> RuntimeProbe:
    """Read the health endpoint only; health does not establish runtime identity."""
    if consent is not True:
        raise MetadataError("explicit local probe consent required")
    payload = _get_json(f"http://127.0.0.1:{_local_port(port)}/health")
    if payload.get("status") != "ok":
        raise MetadataError("runtime did not report ready")
    return RuntimeProbe(backend="llama.cpp", status="reported_ready")
