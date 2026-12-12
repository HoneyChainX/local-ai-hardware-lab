from fastapi.testclient import TestClient
from lahl_api.main import create_app
from lahl_simulation.schemas import SimulationRequest
from lahl_simulation.sdk import assess_compatibility

URL = "/api/developer/v1/compatibility"


def test_compatibility_is_stateless(request_data):
    # A sentinel with no database methods proves that this route does not use them.
    with TestClient(create_app(object()), base_url="http://127.0.0.1") as client:
        response = client.post(URL, json=request_data)
        assert response.status_code == 200
        result = response.json()
        expected = assess_compatibility(SimulationRequest.model_validate(request_data))
        assert result == expected.model_dump(mode="json")
        assert result["saved"] is False
        assert result["evidence"] == "experimental"
        assert client.get("/api/developer/v1/openapi.json").status_code == 200


def test_compatibility_inherits_local_boundary(request_data):
    with TestClient(create_app(object()), base_url="http://127.0.0.1") as client:
        response = client.post(URL, json=request_data, headers={"Origin": "https://example.com"})
        assert response.status_code == 403
        assert client.post(URL, content="{}").status_code == 415
        assert client.post(URL, json={}).status_code == 422


def test_compatibility_unknown_metadata(request_data):
    request_data["model"]["kv_heads"] = None
    with TestClient(create_app(object()), base_url="http://127.0.0.1") as client:
        result = client.post(URL, json=request_data).json()
        assert result["fit_state"] == "unknown_unsupported"
        assert "model.kv_heads" in result["missing_fields"]
