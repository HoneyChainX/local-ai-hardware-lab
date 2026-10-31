import pytest
from lahl_catalog import load_examples
from lahl_simulation import SimulationRequest


@pytest.fixture
def request_data():
    return load_examples()[0]["request"]


@pytest.fixture
def simulation_request(request_data):
    return SimulationRequest.model_validate(request_data)
