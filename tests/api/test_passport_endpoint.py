from fastapi.testclient import TestClient
from lahl_api.main import create_app
from lahl_simulation.passport import build_passport
from lahl_simulation.schemas import SimulationRequest


def test_passport_endpoint_and_boundary(request_data):
    with TestClient(create_app(object()), base_url="http://127.0.0.1") as client:
        url = "/api/developer/v1/passport"
        response = client.post(url, json=request_data)
        assert response.status_code == 200
        expected = build_passport(SimulationRequest.model_validate(request_data))
        assert response.json() == expected.model_dump(mode="json")
        assert response.json()["saved"] is False
        denied = client.post(url, json={}, headers={"Origin": "https://example.com"})
        assert denied.status_code == 403
        assert client.post(url, content="{}").status_code == 415
        assert client.post(url, json={}).status_code == 422
