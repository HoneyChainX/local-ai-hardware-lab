import json

import pytest
from lahl_api import db
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session


def test_cross_site_json_post_cannot_write(client, request_data, pg_engine):
    response = client.post(
        "/api/v1/simulate", json=request_data, headers={"Origin": "https://untrusted.example"}
    )
    assert response.status_code == 403
    with Session(pg_engine) as session:
        assert session.scalar(select(db.Prediction)) is None


def test_rebound_host_is_rejected(client):
    assert client.get("/api/v1/health", headers={"Host": "untrusted.example"}).status_code == 400


def test_rebound_host_and_origin_cannot_persist_a_prediction(client, request_data, pg_engine):
    response = client.post(
        "/api/v1/simulate",
        json=request_data,
        headers={"Host": "untrusted.example", "Origin": "http://untrusted.example:8000"},
    )
    assert response.status_code == 400
    with Session(pg_engine) as session:
        assert session.scalar(select(db.Prediction)) is None


def test_json_content_type_is_required(client, request_data):
    assert client.post("/api/v1/simulate", content=json.dumps(request_data)).status_code == 415


def test_health_checks_all_snapshot_tables(client, pg_engine):
    with pg_engine.begin() as connection:
        connection.execute(text("ALTER TABLE model_artifacts DROP COLUMN data"))
    assert client.get("/api/v1/health").status_code == 503


@pytest.mark.parametrize(
    "table",
    [
        "predictions",
        "hardware_profiles",
        "model_artifacts",
        "runtime_profiles",
        "workload_profiles",
    ],
)
@pytest.mark.parametrize("operation", ["UPDATE", "DELETE", "TRUNCATE"])
def test_snapshot_data_cannot_be_rewritten(client, pg_engine, request_data, table, operation):
    assert client.post("/api/v1/simulate", json=request_data).status_code == 200
    with pytest.raises(DBAPIError) as failure, pg_engine.begin() as connection:
        sql = (
            f"UPDATE {table} SET data = '{{}}'::jsonb"
            if operation == "UPDATE"
            else f"DELETE FROM {table}"
        )
        if operation == "TRUNCATE":
            sql = f"TRUNCATE {table} CASCADE"
        connection.execute(text(sql))
    assert failure.value.orig.sqlstate == "55000"


@pytest.mark.parametrize("body", ["[" * 2000 + "0" + "]" * 2000, '{"x":NaN}', '{"x":Infinity}'])
def test_malformed_numeric_or_deep_json_is_422_not_server_error(client, body):
    response = client.post(
        "/api/v1/simulate", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422


def test_request_size_is_bounded_without_trusting_content_length(client):
    response = client.post(
        "/api/v1/simulate",
        content=b" " * (256 * 1024 + 1),
        headers={"Content-Type": "application/json", "Content-Length": "1"},
    )
    assert response.status_code == 413


def test_nul_text_is_validation_error_and_rolls_back(client, request_data, pg_engine):
    request_data["model"]["label"] = "nul\x00label"
    assert client.post("/api/v1/simulate", json=request_data).status_code == 422
    with Session(pg_engine) as session:
        assert session.scalar(select(db.Prediction)) is None


def test_old_schema_cannot_serve_new_predictions(client, pg_engine, migrate_schema, request_data):
    migrate_schema(pg_engine, "0001_snapshots", downgrade=True)
    assert client.get("/api/v1/health").status_code == 503
    assert client.post("/api/v1/simulate", json=request_data).status_code == 503
    migrate_schema(pg_engine)
    assert client.get("/api/v1/health").status_code == 200


@pytest.mark.parametrize(
    "origin", ["http://127.0.0.1:3000", "http://localhost:3000", "http://127.0.0.1:8000"]
)
def test_documented_local_origins_can_submit(client, request_data, origin):
    assert (
        client.post("/api/v1/simulate", json=request_data, headers={"Origin": origin}).status_code
        == 200
    )
