"""Contract examples below are TEST DOUBLES, never acquired measurements or seed data."""

import copy
from uuid import uuid1, uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st
from lahl_benchmark_schema import LocalReport, MetricId, MetricObservation, RunSettings, Sampling
from lahl_benchmark_schema.models import (
    MAX_SAFE_INTEGER,
    ClockMetadata,
    HardwareSummary,
    NativeCounters,
    TrialReport,
    unavailable,
)
from pydantic import ValidationError


def metric(**overrides):
    data = dict(
        metric=MetricId.TTFT,
        status="valid",
        value=12.5,
        unit="ms",
        scope="client_loopback",
        method="monotonic_token_event",
        source="test_double",
        clock=ClockMetadata(resolution_ms=0.01),
    )
    return MetricObservation(**(data | overrides))


def report():
    settings = RunSettings(trials=1)
    return LocalReport(
        run_id=uuid4(),
        outcome="completed",
        requested_settings=settings,
        test_only=True,
        trials=(
            TrialReport(
                index=1, outcome="completed", observations=(metric(),), effective_settings=settings
            ),
        ),
    )


@pytest.mark.parametrize(
    "value", [-1, MAX_SAFE_INTEGER + 1, float("inf"), float("nan"), True, "12"]
)
def test_metrics_reject_nonfinite_negative_boolean_coerced_or_unsafe_values(value):
    with pytest.raises(ValidationError):
        metric(value=value)


@given(
    st.floats(allow_nan=True, allow_infinity=True).filter(
        lambda x: not 0.01 <= x <= MAX_SAFE_INTEGER
    )
)
def test_invalid_timing_values_never_validate(value):
    with pytest.raises(ValidationError):
        metric(value=value)


@pytest.mark.parametrize(
    "overrides",
    [
        {"value": None},
        {"reason": "runtime_failed"},
        {"method": "process_rss"},
        {"unit": "bytes"},
        {"scope": "device_total"},
        {"source": "none"},
        {"clock": None},
        {"value": 0},
        {"status": "invalid"},
    ],
)
def test_valid_metric_requires_matching_metadata(overrides):
    with pytest.raises(ValidationError):
        metric(**overrides)


def test_missing_measurement_is_null_never_zero():
    result = unavailable(MetricId.GPU_PROCESS)
    assert result.value is None and result.status == "unavailable" and result.source == "none"
    with pytest.raises(ValidationError):
        MetricObservation.model_validate(result.model_copy(update={"value": 0}))


def test_memory_requires_exact_bytes_sampling_and_sampled_maximum_label():
    sampling = Sampling(
        samples=2,
        missing_samples=1,
        requested_interval_ms=100,
        maximum_gap_ms=200,
        window_start_ms=0,
        window_end_ms=200,
    )
    data = dict(
        metric=MetricId.RAM_RSS,
        status="valid",
        value=4096,
        unit="bytes",
        scope="runtime_root_process",
        method="process_rss",
        source="test_double",
        sampling=sampling,
        quality_flags=("sampled_maximum",),
    )
    assert MetricObservation(**data).value == 4096
    for change in (
        {"value": 4096.0},
        {"sampling": None},
        {"quality_flags": ()},
        {"value": MAX_SAFE_INTEGER + 1},
    ):
        with pytest.raises(ValidationError):
            MetricObservation(**(data | change))
    with pytest.raises(ValidationError):
        Sampling.model_validate(sampling.model_copy(update={"window_end_ms": -1}))


@pytest.mark.parametrize(
    "metric_id,expected",
    [
        (MetricId.PROMPT_RATE, 1000 * 512 / 200),
        (MetricId.GENERATION_RATE, 1000 * 127 / 1000),
    ],
)
def test_pinned_rate_contract_uses_actual_processed_tokens_and_decode_steps(metric_id, expected):
    counters = NativeCounters(
        prompt_n=512, cache_n=0, predicted_n=128, prompt_ms=200, predicted_ms=1000
    )
    scope = "runtime_prompt_phase" if metric_id == MetricId.PROMPT_RATE else "runtime_decode_steps"
    data = dict(
        metric=metric_id,
        unit="tokens_per_second",
        scope=scope,
        method="llama_cpp_native_v080",
        value=expected,
        counters=counters,
    )
    assert metric(**data).value == expected
    for change in (
        {"value": expected + 1},
        {"counters": None},
        {"counters": counters.model_copy(update={"cache_n": 1})},
    ):
        with pytest.raises(ValidationError):
            metric(**(data | change))


@pytest.mark.parametrize("predicted_n,duration", [(1, 10), (128, 0.001), (128, 0), (128, -1)])
def test_generation_clamp_or_no_decode_steps_cannot_create_a_rate(predicted_n, duration):
    with pytest.raises(ValidationError):
        metric(
            metric=MetricId.GENERATION_RATE,
            unit="tokens_per_second",
            scope="runtime_decode_steps",
            method="llama_cpp_native_v080",
            value=1,
            counters=NativeCounters(
                prompt_n=512,
                cache_n=0,
                predicted_n=predicted_n,
                prompt_ms=200,
                predicted_ms=duration,
            ),
        )


def test_prompt_rate_does_not_require_an_available_generation_timer():
    assert (
        metric(
            metric=MetricId.PROMPT_RATE,
            unit="tokens_per_second",
            scope="runtime_prompt_phase",
            method="llama_cpp_native_v080",
            value=2560,
            counters=NativeCounters(prompt_n=512, cache_n=0, prompt_ms=200),
        ).status
        == "valid"
    )


@pytest.mark.parametrize(
    "counter_change",
    [
        {"prompt_n": None},
        {"prompt_n": 0},
        {"prompt_ms": None},
        {"prompt_ms": 0},
        {"cache_n": None},
    ],
)
def test_prompt_rate_rejects_missing_or_zero_own_counters(counter_change):
    counters = NativeCounters(prompt_n=512, cache_n=0, prompt_ms=200)
    with pytest.raises(ValidationError):
        metric(
            metric=MetricId.PROMPT_RATE,
            unit="tokens_per_second",
            scope="runtime_prompt_phase",
            method="llama_cpp_native_v080",
            value=2560,
            counters=counters.model_copy(update=counter_change),
        )


def test_no_startup_as_native_model_load_substitution():
    with pytest.raises(ValidationError):
        metric(metric=MetricId.MODEL_LOAD, scope="native_model_load", method="monotonic_readiness")
    with pytest.raises(ValidationError):
        metric(
            metric=MetricId.STARTUP,
            scope="process_startup_and_model_init",
            method="monotonic_readiness",
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("trials", 0),
        ("trials", 4),
        ("trials", True),
        ("slots", True),
        ("slots", 2),
        ("context_tokens", 1),
        ("microbatch_tokens", 513),
        ("input_tokens", 1_000_001),
    ],
)
def test_workload_bounds(field, value):
    with pytest.raises(ValidationError):
        RunSettings(**{field: value})


def test_unified_memory_cannot_claim_dedicated_vram():
    memory = MetricObservation(
        metric=MetricId.GPU_PROCESS,
        status="valid",
        value=4096,
        unit="bytes",
        scope="owned_runtime_process",
        method="nvml_process",
        source="test_double",
        sampling=Sampling(
            samples=2,
            requested_interval_ms=100,
            maximum_gap_ms=100,
            window_start_ms=0,
            window_end_ms=100,
        ),
        quality_flags=("sampled_maximum",),
    )
    trial = TrialReport(index=1, outcome="completed", observations=(memory,))
    with pytest.raises(ValidationError):
        LocalReport(
            run_id=uuid4(),
            outcome="completed",
            test_only=True,
            hardware=HardwareSummary(memory_model="unified"),
            requested_settings=RunSettings(trials=1),
            trials=(trial,),
        )


@pytest.mark.parametrize(
    "change",
    [
        {"test_only": False},
        {"test_only": "false"},
        {"evidence": "measured"},
        {"run_id": uuid1()},
        {"requested_settings": RunSettings(trials=3)},
        {"reason": "runtime_failed"},
        {"outcome": "failed"},
    ],
)
def test_report_cannot_promote_test_data_or_hide_incomplete_protocol(change):
    with pytest.raises(ValidationError):
        LocalReport.model_validate(report().model_copy(update=change))


def test_failed_trial_cannot_claim_complete_measurement_or_omit_reason():
    for changes in ({"outcome": "failed", "reason": "runtime_failed"}, {"outcome": "cancelled"}):
        with pytest.raises(ValidationError):
            TrialReport.model_validate(report().trials[0].model_copy(update=changes))
    with pytest.raises(ValidationError):
        TrialReport(index=1, outcome="completed", observations=(unavailable(MetricId.TTFT),))


@pytest.mark.parametrize(
    "location",
    [
        (),
        ("requested_settings",),
        ("hardware",),
        ("trials", 0),
        ("trials", 0, "observations", 0),
        ("trials", 0, "observations", 0, "clock"),
    ],
)
@given(key=st.text(max_size=20).map(lambda x: "private_" + x), secret=st.text(max_size=50))
def test_unknown_fields_rejected_recursively(location, key, secret):
    data = copy.deepcopy(report().model_dump(mode="json"))
    node = data
    for part in location:
        node = node[part]
    node[key] = secret
    with pytest.raises(ValidationError):
        LocalReport.model_validate(data)
