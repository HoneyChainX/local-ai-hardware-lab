from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from lahl_api.main import create_app

PREFIX = "/api/developer/v1"
COST = {
    "purchase_price": "1000",
    "price_date": "2026-12-12",
    "currency": "ILS",
    "average_watts": "250",
    "hours": "100",
    "tariff_per_kwh": "0.6",
}


@pytest.fixture
def stateless_client():
    with TestClient(create_app(object()), base_url="http://127.0.0.1") as client:
        yield client


def test_model_endpoint_preserves_unknowns(stateless_client, request_data):
    model = request_data["model"]
    body = {
        "configuration": request_data["configuration"],
        "workload": request_data["workload"],
        "models": [model, dict(model, kv_heads=None)],
    }
    response = stateless_client.post(PREFIX + "/models/recommend", json=body)
    assert response.status_code == 200
    assert [row["disposition"] for row in response.json()] == [
        "conditional_candidate",
        "needs_evidence",
    ]


def test_optimizer_endpoint_has_explainable_evidence(stateless_client, request_data):
    unknown = deepcopy(request_data)
    unknown["model"]["kv_heads"] = None
    response = stateless_client.post(
        PREFIX + "/configurations/optimize", json={"candidates": [request_data, unknown]}
    )
    assert response.status_code == 200
    a, b = response.json()
    assert a["pareto_candidate"] is True
    assert a["evidence"] == "experimental"
    assert b["pareto_candidate"] is False
    assert "model.kv_heads" in b["assessment"]["missing_fields"]


def test_cost_endpoint_omits_performance_ratio(stateless_client):
    response = stateless_client.post(PREFIX + "/cost", json=COST)
    assert response.status_code == 200
    assert float(response.json()["total_cost"]) == 1015
    assert response.json()["throughput_per_currency"] is None


@pytest.mark.parametrize("value", ["1.0000000000000", "0e-100", "-1", "NaN"])
def test_invalid_cost_is_422(stateless_client, value):
    response = stateless_client.post(PREFIX + "/cost", json=dict(COST, average_watts=value))
    assert response.status_code == 422


@pytest.mark.parametrize("route", ["/cost", "/models/recommend", "/configurations/optimize"])
def test_developer_routes_keep_local_boundary(stateless_client, route):
    response = stateless_client.post(
        PREFIX + route, json={}, headers={"Origin": "https://example.com"}
    )
    assert response.status_code == 403
    assert stateless_client.post(PREFIX + route, content="{}").status_code == 415
    assert stateless_client.post(PREFIX + route, json={}).status_code == 422
