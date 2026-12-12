import json

from lahl_simulation.__main__ import main


def test_decision_cli_commands(request_data, tmp_path, capsys):
    inputs = {
        "compatibility": request_data,
        "recommend": {
            "configuration": request_data["configuration"],
            "workload": request_data["workload"],
            "models": [request_data["model"]],
        },
        "optimize": {"candidates": [request_data]},
        "cost": {
            "purchase_price": "1000",
            "price_date": "2026-12-12",
            "currency": "ILS",
            "average_watts": "250",
            "hours": "100",
            "tariff_per_kwh": "0.6",
        },
    }
    path = tmp_path / "scenario.json"
    for command, body in inputs.items():
        path.write_text(json.dumps(body), encoding="utf-8")
        assert main([command, str(path)]) == 0
        assert json.loads(capsys.readouterr().out)
