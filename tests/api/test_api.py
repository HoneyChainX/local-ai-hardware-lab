from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from lahl_api import db
from lahl_api.main import create_app
from lahl_simulation import SimulationRequest, estimate
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session


def test_health_reports_readiness_and_telemetry_off(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ready"
    assert response.json()["telemetry_enabled"] is False


def test_simulation_saved_with_reproducible_inputs(client, pg_engine, request_data):
    response = client.post("/api/v1/simulate", json=request_data)
    assert response.status_code == 200
    payload = response.json()
    assert payload["result"] == estimate(SimulationRequest.model_validate(request_data)).model_dump(
        mode="json"
    )
    with Session(pg_engine) as session:
        prediction = session.scalar(select(db.Prediction))
        assert str(prediction.id) == payload["prediction_id"]
        assert prediction.data == payload["result"]
        assert prediction.evidence_level == "experimental"
        assert prediction.schema_version == 1
        assert session.get(db.ModelArtifact, prediction.model_id).data["revision"] == (
            "synthetic-example-v1"
        )


def test_comparison_uses_shared_model_workload_and_one_transaction(client, pg_engine, request_data):
    second = deepcopy(request_data["configuration"])
    second["hardware"]["label"] = "Different hypothetical memory capacity"
    second["hardware"]["gpu"]["usable_vram_bytes"] = 2**30
    response = client.post(
        "/api/v1/compare",
        json={
            "model": request_data["model"],
            "workload": request_data["workload"],
            "configurations": [request_data["configuration"], second],
        },
    )
    assert response.status_code == 200
    payload = response.json()
    a, b = payload["predictions"]
    assert a["result"]["inputs"]["model"] == b["result"]["inputs"]["model"]
    assert a["result"]["inputs"]["workload"] == b["result"]["inputs"]["workload"]
    assert a["result"]["fit_state"] == "supported"
    assert b["result"]["fit_state"] == "unlikely"
    with Session(pg_engine) as session:
        predictions = session.scalars(select(db.Prediction)).all()
        assert len(predictions) == 2
        assert len({p.workload_id for p in predictions}) == 1
        assert len({p.model_id for p in predictions}) == 1
        assert {str(p.comparison_id) for p in predictions} == {payload["comparison_id"]}
        assert session.scalar(select(func.count()).select_from(db.HardwareProfile)) == 2


def test_missing_metadata_returns_unknown_not_fabricated_values(client, request_data):
    request_data["model"]["kv_heads"] = None
    response = client.post("/api/v1/simulate", json=request_data)
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["kv_cache_bytes"] is None
    assert result["fit_state"] == "unknown_unsupported"
    assert "model.kv_heads" in result["missing_fields"]


def test_validation_and_client_cannot_inject_measured_evidence(request_data):
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        request_data["evidence"] = {"level": "measured"}
        assert client.post("/api/v1/simulate", json=request_data).status_code == 422
        request_data.pop("evidence")
        request_data["workload"]["context_tokens"] = -1
        assert client.post("/api/v1/simulate", json=request_data).status_code == 422


@pytest.mark.parametrize("count", [0, 1, 11])
def test_comparison_rejects_invalid_candidate_count(request_data, count):
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response = client.post(
            "/api/v1/compare",
            json={
                "model": request_data["model"],
                "workload": request_data["workload"],
                "configurations": [request_data["configuration"]] * count,
            },
        )
    assert response.status_code == 422


def test_comparison_rejects_candidate_specific_workloads(request_data):
    candidate = dict(request_data["configuration"], workload=request_data["workload"])
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response = client.post(
            "/api/v1/compare",
            json={
                "model": request_data["model"],
                "workload": request_data["workload"],
                "configurations": [candidate, candidate],
            },
        )
    assert response.status_code == 422


def test_database_unavailable_is_explicit_503(request_data):
    engine = db.make_engine("postgresql+psycopg://lab:lab@127.0.0.1:1/lab_test")
    try:
        with TestClient(create_app(engine), base_url="http://127.0.0.1") as client:
            assert client.get("/api/v1/health").status_code == 503
            response = client.post("/api/v1/simulate", json=request_data)
            assert response.status_code == 503
            assert "No prediction was saved" in response.json()["detail"]
            assert "postgresql" not in response.text
    finally:
        engine.dispose()


def test_failed_comparison_rolls_back_all_snapshots(client, pg_engine, request_data, monkeypatch):
    original = db.record_prediction
    calls = 0

    def fail_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OperationalError("deliberate database failure", {}, RuntimeError("test"))
        return original(*args, **kwargs)

    monkeypatch.setattr(db, "record_prediction", fail_second)
    response = client.post(
        "/api/v1/compare",
        json={
            "model": request_data["model"],
            "workload": request_data["workload"],
            "configurations": [request_data["configuration"]] * 2,
        },
    )
    assert response.status_code == 503
    with Session(pg_engine) as session:
        for table in db.Base.metadata.sorted_tables:
            assert session.scalar(select(func.count()).select_from(table)) == 0


def test_migrations_round_trip_and_missing_schema_health(pg_engine, migrate_schema):
    assert "predictions" in inspect(pg_engine).get_table_names()
    migrate_schema(pg_engine, "base", downgrade=True)
    assert "predictions" not in inspect(pg_engine).get_table_names()
    with TestClient(create_app(pg_engine), base_url="http://127.0.0.1") as client:
        assert client.get("/api/v1/health").status_code == 503
    migrate_schema(pg_engine)
    assert "predictions" in inspect(pg_engine).get_table_names()
