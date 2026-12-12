import pytest
from lahl_simulation import integrations
from lahl_simulation.discovery import discover_hardware

REVISION = "a" * 40


def test_hf_requires_explicit_opt_in(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("unexpected network access")

    monkeypatch.setattr(integrations, "_get_json", denied)
    with pytest.raises(integrations.MetadataError):
        integrations.fetch_hf_llama_config("example/model", REVISION)
    with pytest.raises(integrations.MetadataError):
        integrations.fetch_hf_llama_config("../model", REVISION, allow_network=True)


def test_hf_pinned_config_mapping(monkeypatch):
    def fake(url, *, allow_hf):
        assert allow_hf is True
        assert url == f"https://huggingface.co/example/model/resolve/{REVISION}/config.json"
        return {"model_type": "llama", "num_hidden_layers": 32}

    monkeypatch.setattr(integrations, "_get_json", fake)
    model = integrations.fetch_hf_llama_config("example/model", REVISION, allow_network=True)
    assert model.layers == 32
    assert model.artifact_bytes is None
    assert model.kv_dtype is None


def test_local_probes_explicit_and_narrow(monkeypatch):
    calls = []

    def fake(url):
        calls.append(url)
        return {"version": "0.5.0", "status": "ok", "private": "discard"}

    monkeypatch.setattr(integrations, "_get_json", fake)
    with pytest.raises(integrations.MetadataError):
        integrations.probe_ollama()
    with pytest.raises(integrations.MetadataError):
        integrations.probe_llama_cpp(0, consent=True)
    ollama = integrations.probe_ollama(consent=True)
    llama = integrations.probe_llama_cpp(consent=True)
    assert calls == ["http://127.0.0.1:11434/api/version", "http://127.0.0.1:8080/health"]
    assert ollama.version == "0.5.0"
    assert llama.version is None
    assert "private" not in ollama.model_dump()


def test_redirect_refused():
    for url in ("https://example.com/x", "http://huggingface.co/api/resolve-cache/models/a"):
        with pytest.raises(integrations.MetadataError):
            integrations._Redirects(True).redirect_request(None, None, 302, "", {}, url)
    with pytest.raises(integrations.MetadataError):
        integrations._Redirects(False).redirect_request(
            None, None, 302, "", {}, "http://127.0.0.1:8080/health"
        )


def test_discovery_coarse_and_consent(monkeypatch):
    monkeypatch.setattr("platform.system", lambda: "Linux")
    monkeypatch.setattr("platform.machine", lambda: "AMD64")
    monkeypatch.setattr("lahl_simulation.discovery._total_ram", lambda system: 16 * 2**30)
    with pytest.raises(ValueError):
        discover_hardware()
    result = discover_hardware(consent=True)
    assert result.os == "linux"
    assert result.cpu_architecture == "x86_64"
    assert result.os_reported_total_ram_bytes == 16 * 2**30
    assert result.usable_ram_bytes is None
    assert result.usable_vram_bytes is None
