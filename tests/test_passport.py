import json

from lahl_simulation.__main__ import main
from lahl_simulation.estimator import estimate
from lahl_simulation.passport import build_passport
from lahl_simulation.schemas import SimulationRequest


def test_passport_matches_estimator_and_omits_labels(request_data):
    request_data["configuration"]["hardware"]["label"] = "private-canary"
    request = SimulationRequest.model_validate(request_data)
    result = build_passport(request)
    expected = estimate(request)
    assert result.readiness == "conditional_fit"
    assert result.gpu.required_bytes == expected.gpu.required_bytes
    assert result.ram.required_bytes == expected.ram.required_bytes
    assert result.gpu.shortfall_upper_bytes == 0
    assert result.verified_execution is False
    assert "private-canary" not in result.model_dump_json()


def test_shortfall_not_an_upgrade_recommendation(request_data):
    request_data["configuration"]["hardware"]["gpu"]["usable_vram_bytes"] = 1
    result = build_passport(SimulationRequest.model_validate(request_data))
    assert result.readiness == "memory_shortfall"
    assert result.gpu.shortfall_lower_bytes > 0
    assert result.gpu.shortfall_upper_bytes >= result.gpu.shortfall_lower_bytes


def test_unknown_is_not_zero_shortfall(request_data):
    request_data["model"]["kv_heads"] = None
    result = build_passport(SimulationRequest.model_validate(request_data))
    assert result.readiness == "needs_evidence"
    assert result.gpu.shortfall_upper_bytes is None
    assert "model.kv_heads" in result.missing_fields


def test_passport_cli(request_data, tmp_path, capsys):
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request_data), encoding="utf-8")
    assert main(["passport", str(path)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["schema_version"] == "1"
    assert result["verified_execution"] is False
