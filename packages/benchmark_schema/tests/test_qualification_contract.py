"""Standalone schema-only M2.1 checks. No agent, model or runtime required."""

import pytest
from lahl_benchmark_schema.qualification import QualificationEnvironment, QualificationSummary
from pydantic import ValidationError


def environment():
    return {
        "kernel": {"major": 6, "minor": 8, "patch": 0},
        "python": {"major": 3, "minor": 12, "patch": 3},
        "affinity_logical_cpus": 2,
        "page_bytes": 4096,
        "monotonic_resolution_ms": 0.001,
        "cpu_quota_us": 100000,
        "cpu_period_us": 100000,
    }


@pytest.mark.parametrize(
    "key,value",
    [
        ("page_bytes", 4097),
        ("page_bytes", True),
        ("page_bytes", "4096"),
        ("swap_limit_bytes", False),
        ("memory_limit_bytes", 3221225472.0),
        ("task_limit", "128"),
        ("cpu_quota_us", 200000),
        ("cpu_period_us", 0),
        ("monotonic_resolution_ms", float("nan")),
        ("monotonic_resolution_ms", float("inf")),
        ("monotonic_resolution_ms", True),
        ("monotonic_resolution_ms", 0),
        ("affinity_logical_cpus", 0),
        ("hostname", "SECRET"),
        ("os", "/home/SECRET"),
        ("architecture", "serial:SECRET"),
    ],
)
def test_environment_accepts_only_bounded_typed_nonidentifying_values(key, value):
    with pytest.raises(ValidationError):
        QualificationEnvironment.model_validate(environment() | {key: value})


def test_minimal_valid_environment_and_separate_versioned_schema():
    assert QualificationEnvironment.model_validate(environment()).network == "loopback_only"
    schema = QualificationSummary.model_json_schema()
    assert schema["properties"]["schema_version"]["const"] == "0.2.1-qualification-v1"
    assert schema["properties"]["source_schema_version"]["const"] == "0.2.0-m2"
    assert schema["properties"]["evidence_kind"]["enum"] == [
        "measured_observation",
        "simulated_fixture",
        "unverified_report",
    ]
