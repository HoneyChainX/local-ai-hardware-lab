import json
from decimal import Decimal

import pytest
from lahl_simulation import SimulationRequest, estimate
from lahl_simulation.__main__ import main
from lahl_simulation.economics import energy_cost
from lahl_simulation.schemas import CompareRequest
from lahl_simulation.sdk import compare


def test_compare_parity(request_data):
    request = CompareRequest.model_validate(
        {
            "model": request_data["model"],
            "workload": request_data["workload"],
            "configurations": [request_data["configuration"]] * 2,
        }
    )
    expected = estimate(SimulationRequest.model_validate(request_data))
    assert compare(request) == [expected, expected]


def test_estimate_cli(request_data, tmp_path, capsys):
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request_data), encoding="utf-8")
    assert main(["estimate", str(path)]) == 0
    observed = json.loads(capsys.readouterr().out)
    assert observed == estimate(SimulationRequest.model_validate(request_data)).model_dump(
        mode="json"
    )


def test_invalid_cli_does_not_echo_input(tmp_path, capsys):
    path = tmp_path / "request.json"
    path.write_text('{"private_canary": "do-not-echo"}', encoding="utf-8")
    assert main(["estimate", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "do-not-echo" not in captured.err


def test_energy_cost():
    result = energy_cost(
        average_watts=Decimal("250"),
        hours=Decimal("8"),
        tariff_per_kwh=Decimal("0.60"),
        currency="ils",
    )
    assert result.energy_kwh == Decimal("2")
    assert result.cost == Decimal("1.20")
    assert result.currency == "ILS"


@pytest.mark.parametrize("watts", ["-1", "NaN", "Infinity", "100001", "1e-13"])
def test_energy_rejects_invalid_values(watts):
    with pytest.raises(ValueError):
        energy_cost(
            average_watts=Decimal(watts),
            hours=Decimal("8"),
            tariff_per_kwh=Decimal("0.6"),
            currency="ILS",
        )


def test_energy_cli(capsys):
    args = ["energy", "--watts", "250", "--hours", "8", "--tariff", "0.6", "--currency", "ILS"]
    assert main(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert Decimal(result["cost"]) == Decimal("1.2")
    assert result["evidence"] == "caller_supplied_scenario"
