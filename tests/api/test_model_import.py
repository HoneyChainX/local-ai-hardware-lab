from fastapi.testclient import TestClient
from lahl_api.main import create_app


def test_model_import_offline_and_unverified():
    with TestClient(create_app(object()), base_url="http://127.0.0.1") as client:
        body = {
            "repo_id": "example/model",
            "revision": "a" * 40,
            "config": {"model_type": "llama", "num_hidden_layers": 32},
        }
        url = "/api/developer/v1/models/import"
        response = client.post(url, json=body)
        assert response.status_code == 200
        assert response.json()["layers"] == 32
        assert response.json()["artifact_bytes"] is None
        assert response.json()["kv_dtype"] is None
        assert client.post(url, json=dict(body, revision="main")).status_code == 422
        denied = client.post(url, json=body, headers={"Origin": "https://example.com"})
        assert denied.status_code == 403
