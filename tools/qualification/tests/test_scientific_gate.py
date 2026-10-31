"""Explicit TEST-ONLY observations, never an empirical report or seeded dataset."""

from uuid import uuid4

import pytest
from lahl_benchmark_schema import (
    LocalReport,
    MetricId,
    MetricObservation,
    RunSettings,
    Sampling,
    TrialReport,
    unavailable,
)
from lahl_benchmark_schema.models import ClockMetadata, NativeCounters, RuntimeObservation

from tools.qualification.policy import QualificationError
from tools.qualification.worker import real_report_checks, scientific_checks


def fixture_report():
    counters = NativeCounters(
        prompt_n=512, predicted_n=128, decode_steps=127, cache_n=0, prompt_ms=100, predicted_ms=1000
    )
    observations = [
        MetricObservation(
            metric=MetricId.PROMPT_RATE,
            status="valid",
            value=5120,
            unit="tokens_per_second",
            scope="runtime_prompt_phase",
            method="llama_cpp_native_v080",
            source="test_double",
            phase="prompt",
            clock=ClockMetadata(resolution_ms=0.001),
            counters=counters,
        ),
        MetricObservation(
            metric=MetricId.GENERATION_RATE,
            status="valid",
            value=127,
            unit="tokens_per_second",
            scope="runtime_decode_steps",
            method="llama_cpp_native_v080",
            source="test_double",
            phase="generation",
            clock=ClockMetadata(resolution_ms=0.001),
            counters=counters,
        ),
        MetricObservation(
            metric=MetricId.TTFT,
            status="valid",
            value=12,
            unit="ms",
            scope="client_loopback",
            method="monotonic_token_event",
            source="test_double",
            clock=ClockMetadata(resolution_ms=0.001),
        ),
        MetricObservation(
            metric=MetricId.STARTUP,
            status="valid",
            value=20,
            unit="ms",
            scope="process_startup_and_model_init",
            method="monotonic_readiness",
            source="test_double",
            clock=ClockMetadata(resolution_ms=0.001, readiness_poll_interval_ms=50),
        ),
        MetricObservation(
            metric=MetricId.RAM_RSS,
            status="valid",
            value=4096,
            unit="bytes",
            scope="runtime_root_process",
            method="linux_proc_stat_rss",
            source="test_double",
            sampling=Sampling(
                samples=2,
                requested_interval_ms=100,
                maximum_gap_ms=100,
                window_start_ms=0,
                window_end_ms=100,
            ),
            quality_flags=("sampled_maximum",),
        ),
        unavailable(MetricId.MODEL_LOAD, "counter_unavailable"),
    ]
    for metric in (MetricId.GPU_PROCESS, MetricId.GPU_DEVICE, MetricId.GPU_RESOURCE):
        observations.append(
            unavailable(metric, "not_applicable").model_copy(update={"status": "not_applicable"})
        )
    runtime = RuntimeObservation(
        reference_commit="8642541b255bfb5dc39cd351a178be09013a55d6",
        reported_commit_prefix_length=7,
        effective_context_tokens=4096,
        effective_output_limit=128,
        effective_speculation="disabled",
    )
    return LocalReport(
        run_id=uuid4(),
        outcome="completed",
        test_only=True,
        requested_settings=RunSettings(),
        protocol_id="llama_cpp_local_cpu_v1",
        model_identity="withheld_local",
        comparison_eligibility="ineligible_local_only",
        upload_status="disabled_m2",
        trials=tuple(
            TrialReport(
                index=index,
                outcome="completed",
                observations=tuple(observations),
                runtime=runtime,
                runtime_counters=counters,
                quality_flags=("partial_effective_settings", "cold_cache_unknown"),
            )
            for index in (1, 2, 3)
        ),
    )


def test_scientific_contract_can_be_tested_without_promoting_fixture_evidence():
    report = fixture_report()
    scientific_checks(report)  # Pure contract logic; NOT a real qualification decision.
    assert report.test_only and report.evidence == "none"
    with pytest.raises(QualificationError):
        real_report_checks(report)


@pytest.mark.parametrize("change", [{"cache_n": 1}, {"decode_steps": 128}, {"prompt_n": 511}])
def test_counter_reuse_decode_off_by_one_or_workload_change_cannot_qualify(change):
    report = fixture_report()
    first = report.trials[0]
    bad = first.model_copy(
        update={"runtime_counters": first.runtime_counters.model_copy(update=change)}
    )
    with pytest.raises(QualificationError):
        scientific_checks(report.model_copy(update={"trials": (bad, *report.trials[1:])}))
