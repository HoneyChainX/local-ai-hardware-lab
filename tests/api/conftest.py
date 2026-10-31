import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from lahl_api.main import create_app
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]


def _migrate(engine, revision="head", downgrade=False):
    config = Config(str(ROOT / "services/api/alembic.ini"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        (command.downgrade if downgrade else command.upgrade)(config, revision)


@pytest.fixture
def pg_engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL integration tests.")
    if not make_url(url).database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL database must end in _test; refusing a non-test database.")
    admin = create_engine(url, connect_args={"connect_timeout": 3}, hide_parameters=True)
    schema = "test_" + uuid4().hex
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(
        url,
        hide_parameters=True,
        connect_args={"options": f"-csearch_path={schema}"},
    )
    try:
        _migrate(engine)
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


@pytest.fixture
def client(pg_engine):
    with TestClient(create_app(pg_engine), base_url="http://127.0.0.1") as client:
        yield client


@pytest.fixture
def migrate_schema():
    return _migrate
