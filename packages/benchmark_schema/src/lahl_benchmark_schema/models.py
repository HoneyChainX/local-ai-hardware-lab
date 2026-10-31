"""M1 local-only contract. No free-text, artifact identity, paths, or hardware IDs."""

import math
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

AGENT_VERSION = "0.2.0a2"
SCHEMA_VERSION = "0.2.0-m2"
MAX_SAFE_INTEGER = 2**53 - 1
Count = Annotated[int, Field(strict=True, ge=0, le=MAX_SAFE_INTEGER)]
PositiveCount = Annotated[int, Field(strict=True, gt=0, le=MAX_SAFE_INTEGER)]
Number = Annotated[float, Field(strict=True, ge=0, le=MAX_SAFE_INTEGER, allow_inf_nan=False)]
Backend = Literal["cpu", "cuda", "hip", "vulkan", "metal"]
Reason = Literal[
    "adapter_not_implemented",
    "provider_unavailable",
    "permission_denied",
    "not_applicable",
    "cancelled",
    "deadline_exceeded",
    "runtime_failed",
    "provider_failed",
    "invalid_observation",
    "no_observations",
    "counter_unavailable",
    "clock_resolution",
    "coverage_gap",
    "unsupported_platform",
    "unsupported_runtime",
    "unsupported_backend",
    "unsupported_profile",
    "plan_changed",
    "unsafe_environment",
    "protocol_mismatch",
    "runtime_exited",
    "port_conflict",
]


class ClosedModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, revalidate_instances="always")


class MetricId(StrEnum):
    GPU_PROCESS = "gpu_process_used_bytes"
    GPU_DEVICE = "gpu_device_used_bytes"
    GPU_RESOURCE = "gpu_resource_allocated_bytes"
    RAM_RSS = "ram_process_rss_bytes"
    PROMPT_RATE = "prompt_tokens_per_second"
    GENERATION_RATE = "generation_tokens_per_second"
    TTFT = "ttft_client_ms"
    STARTUP = "startup_to_ready_ms"
    MODEL_LOAD = "native_model_load_ms"


# Provider and accounting scope are part of the metric identity; they are not interchangeable.
METRIC_CONTRACTS = {
    MetricId.GPU_PROCESS: ("bytes", "owned_runtime_process", {"nvml_process", "amd_smi_vram"}),
    MetricId.GPU_DEVICE: ("bytes", "device_total", {"nvml_device", "amd_smi_device"}),
    MetricId.GPU_RESOURCE: ("bytes", "shared_resource_allocator", {"metal_in_process"}),
    MetricId.RAM_RSS: ("bytes", "runtime_root_process", {"process_rss", "linux_proc_stat_rss"}),
    MetricId.PROMPT_RATE: ("tokens_per_second", "runtime_prompt_phase", {"llama_cpp_native_v080"}),
    MetricId.GENERATION_RATE: (
        "tokens_per_second",
        "runtime_decode_steps",
        {"llama_cpp_native_v080"},
    ),
    MetricId.TTFT: ("ms", "client_loopback", {"monotonic_token_event"}),
    MetricId.STARTUP: ("ms", "process_startup_and_model_init", {"monotonic_readiness"}),
    MetricId.MODEL_LOAD: ("ms", "native_model_load", {"runtime_model_load"}),
}


class RunSettings(ClosedModel):
    backend: Backend = "cpu"
    context_tokens: Annotated[int, Field(strict=True, ge=1, le=1_000_000)] = 4096
    input_tokens: Annotated[int, Field(strict=True, ge=1, le=1_000_000)] = 512
    output_tokens: Annotated[int, Field(strict=True, ge=1, le=1_000_000)] = 128
    batch_tokens: Annotated[int, Field(strict=True, ge=1, le=1_000_000)] = 512
    microbatch_tokens: Annotated[int, Field(strict=True, ge=1, le=1_000_000)] = 128
    slots: Annotated[int, Field(strict=True, ge=1, le=1)] = 1
    trials: Annotated[int, Field(strict=True, ge=1, le=3)] = 3

    @model_validator(mode="after")
    def consistent(self):
        if self.input_tokens + self.output_tokens > self.context_tokens:
            raise ValueError("token counts exceed context")
        if self.microbatch_tokens > self.batch_tokens:
            raise ValueError("microbatch exceeds batch")
        return self


class HardwareSummary(ClosedModel):
    accelerator_vendor: Literal["unknown", "none", "nvidia", "amd", "apple"] = "unknown"
    memory_model: Literal["unknown", "none", "dedicated", "unified"] = "unknown"
    cpu_isa: Literal["unknown", "x86_64", "arm64"] = "unknown"
    ram_capacity_bucket: Literal["unknown", "up_to_8_gib", "9_to_32_gib", "over_32_gib"] = "unknown"


class Sampling(ClosedModel):
    samples: PositiveCount
    missing_samples: Count = 0
    requested_interval_ms: Annotated[int, Field(strict=True, ge=1, le=1000)]
    maximum_gap_ms: Number
    window_start_ms: Number
    window_end_ms: Number

    @model_validator(mode="after")
    def ordered(self):
        if self.window_start_ms > self.window_end_ms:
            raise ValueError("sampling window is reversed")
        return self


class ClockMetadata(ClosedModel):
    resolution_ms: Annotated[float, Field(strict=True, gt=0, le=1000, allow_inf_nan=False)]
    readiness_poll_interval_ms: (
        Annotated[float, Field(strict=True, gt=0, le=10_000, allow_inf_nan=False)] | None
    ) = None


class NativeCounters(ClosedModel):
    """Pinned v0.8.0 counters, not requested or inferred token counts."""

    prompt_n: Count | None = None
    cache_n: Count | None = None
    predicted_n: Count | None = None
    prompt_ms: Number | None = None
    predicted_ms: Number | None = None
    decode_steps: Count | None = None

    @model_validator(mode="after")
    def decode_count(self):
        if self.decode_steps is not None and (
            self.predicted_n is None or self.decode_steps != max(self.predicted_n - 1, 0)
        ):
            raise ValueError("decode steps do not match the pinned generation counter")
        return self


class MetricObservation(ClosedModel):
    metric: MetricId
    status: Literal["valid", "unavailable", "not_applicable", "invalid", "incomplete"]
    value: Count | Number | None = None
    unit: Literal["bytes", "ms", "tokens_per_second"]
    scope: Literal[
        "owned_runtime_process",
        "device_total",
        "shared_resource_allocator",
        "runtime_root_process",
        "runtime_prompt_phase",
        "runtime_decode_steps",
        "client_loopback",
        "process_startup_and_model_init",
        "native_model_load",
    ]
    method: Literal[
        "unavailable",
        "nvml_process",
        "amd_smi_vram",
        "nvml_device",
        "amd_smi_device",
        "metal_in_process",
        "process_rss",
        "linux_proc_stat_rss",
        "llama_cpp_native_v080",
        "monotonic_token_event",
        "monotonic_readiness",
        "runtime_model_load",
    ] = "unavailable"
    source: Literal["none", "observed", "test_double"] = "none"
    reason: Reason | None = None
    phase: Literal["startup", "prompt", "generation", "whole_trial"] = "whole_trial"
    sampling: Sampling | None = None
    clock: ClockMetadata | None = None
    counters: NativeCounters | None = None
    quality_flags: tuple[
        Literal[
            "sampled_maximum",
            "incomplete_window",
            "shared_memory_overlap",
            "coverage_gap",
            "incomplete_scope",
        ],
        ...,
    ] = ()

    @model_validator(mode="after")
    def validate_semantics(self):
        unit, scope, methods = METRIC_CONTRACTS[self.metric]
        if self.unit != unit or self.scope != scope:
            raise ValueError("metric unit/scope mismatch")
        if self.status == "valid" and (self.value is None or self.reason is not None):
            raise ValueError("valid metrics need an observed value and no failure reason")
        if self.status != "valid" and self.reason is None:
            raise ValueError("non-valid metrics need a reason")
        if self.status in {"unavailable", "not_applicable", "invalid"} and self.value is not None:
            raise ValueError("unavailable/invalid metrics cannot contain a value")
        if self.value is not None:
            if self.source == "none" or self.method not in methods:
                raise ValueError("values require a recognized observation source/method")
            if self.unit == "bytes" and type(self.value) is not int:
                raise ValueError("byte values must be exact integers")
            if self.unit == "tokens_per_second" and self.value <= 0:
                raise ValueError("rates must be positive observed values")
            if self.unit == "bytes" and self.sampling is None:
                raise ValueError("memory observations require sampling metadata")
            if self.unit == "bytes" and "sampled_maximum" not in self.quality_flags:
                raise ValueError("sampled memory must be labeled as sampled")
            if self.unit != "bytes" and self.clock is None:
                raise ValueError("timing observations require clock resolution")
            if self.unit == "ms":
                if self.value < self.clock.resolution_ms:
                    raise ValueError("duration is below clock resolution")
                if (
                    self.metric == MetricId.STARTUP
                    and self.clock.readiness_poll_interval_ms is None
                ):
                    raise ValueError("readiness duration requires polling interval")
            if self.unit == "tokens_per_second":
                if self.counters is None or self.counters.cache_n != 0:
                    raise ValueError("rates require actual uncached counters")
                count, duration = self.counters.prompt_n, self.counters.prompt_ms
                if self.metric == MetricId.GENERATION_RATE:
                    count = (
                        None if self.counters.predicted_n is None else self.counters.predicted_n - 1
                    )
                    duration = self.counters.predicted_ms
                    if count is None or count < 1 or duration is None or duration <= 0.001:
                        raise ValueError("no meaningful decode duration/steps")
                if count is None or count <= 0 or duration is None or duration <= 0:
                    raise ValueError("no meaningful processed-token count/duration")
                if duration < self.clock.resolution_ms or not math.isclose(
                    self.value, 1000 * count / duration, rel_tol=1e-9, abs_tol=1e-9
                ):
                    raise ValueError("rate does not match source counters/resolution")
        elif self.source != "none" or self.method != "unavailable":
            raise ValueError("absent values must not claim an observation source")
        elif self.sampling is not None or self.clock is not None or self.counters is not None:
            raise ValueError("absent values must not claim measurement metadata")
        if self.status == "incomplete" and "incomplete_window" not in self.quality_flags:
            raise ValueError("partial observations require incomplete-window disclosure")
        return self


def unavailable(metric: MetricId, reason: Reason = "provider_unavailable") -> MetricObservation:
    unit, scope, _ = METRIC_CONTRACTS[metric]
    return MetricObservation(
        metric=metric, status="unavailable", unit=unit, scope=scope, reason=reason
    )


class RuntimeObservation(ClosedModel):
    name: Literal["llama_cpp"] = "llama_cpp"
    reference_commit: Literal["8642541b255bfb5dc39cd351a178be09013a55d6"]
    reported_commit_prefix_length: Annotated[int, Field(strict=True, ge=7, le=40)]
    adapter: Literal["cpu_linux_v080"] = "cpu_linux_v080"
    version_verification: Literal["self_reported_prefix_match"] = "self_reported_prefix_match"
    effective_context_tokens: PositiveCount
    effective_slots: PositiveCount = 1
    effective_output_limit: PositiveCount | None = None
    effective_seed: Count | None = None
    effective_temperature: Number | None = None
    effective_ignore_eos: Annotated[bool, Field(strict=True)] | None = None
    effective_speculation: Literal["disabled", "unknown"] = "unknown"
    # Stock /props does not expose actual batch, microbatch, device or KV placement.
    effective_batch_tokens: None = None
    effective_microbatch_tokens: None = None
    effective_gpu_layers: None = None
    settings_verification: Literal["partial"] = "partial"
    requested_cpu_threads: Literal[1] = 1
    requested_cpu_batch_threads: Literal[1] = 1
    effective_cpu_threads: None = None
    requested_gpu_layers: Literal[0] = 0
    requested_kv_placement: Literal["cpu"] = "cpu"
    requested_kv_precision: Literal["f16"] = "f16"
    requested_warmup: Literal["disabled"] = "disabled"
    requested_fit_adjustment: Literal["disabled"] = "disabled"


class TrialReport(ClosedModel):
    index: Annotated[int, Field(strict=True, ge=1, le=3)]
    outcome: Literal["completed", "failed", "cancelled", "timed_out"]
    reason: Reason | None = None
    observations: Annotated[tuple[MetricObservation, ...], Field(max_length=len(MetricId))] = ()
    effective_settings: RunSettings | None = None
    runtime: RuntimeObservation | None = None
    runtime_counters: NativeCounters | None = None
    quality_flags: tuple[Literal["partial_effective_settings", "cold_cache_unknown"], ...] = ()

    @model_validator(mode="after")
    def validate_trial(self):
        ids = [item.metric for item in self.observations]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate metric in trial")
        if self.outcome == "completed":
            if self.reason is not None or not any(
                item.status == "valid" for item in self.observations
            ):
                raise ValueError("completed trial requires valid observations")
        elif self.reason is None:
            raise ValueError("failed trial requires a reason")
        if self.outcome == "cancelled" and self.reason != "cancelled":
            raise ValueError("cancellation requires a cancellation reason")
        if self.outcome == "timed_out" and self.reason != "deadline_exceeded":
            raise ValueError("timeout requires a deadline reason")
        if self.outcome == "failed" and self.reason in {"cancelled", "deadline_exceeded"}:
            raise ValueError("stop reasons require their explicit outcome")
        if self.outcome != "completed" and any(
            item.status == "valid" for item in self.observations
        ):
            raise ValueError("failed trials cannot claim complete-window measurements")
        return self


class LocalReport(ClosedModel):
    schema_version: Literal["0.2.0-m1", "0.2.0-m2"] = SCHEMA_VERSION
    agent_version: Literal["0.2.0a1", "0.2.0a2"] = AGENT_VERSION
    record_kind: Literal["benchmark_local_report"] = "benchmark_local_report"
    protocol_id: Literal["llama_cpp_text_fresh_v1", "llama_cpp_local_cpu_v1"] = (
        "llama_cpp_text_fresh_v1"
    )
    run_id: UUID = Field(..., description="Fresh random UUID4, never device-derived")
    outcome: Literal["not_run", "completed", "failed", "cancelled", "timed_out"]
    reason: Reason | None = None
    requested_settings: RunSettings
    hardware: HardwareSummary = Field(default_factory=HardwareSummary)
    model_identity: Literal["withheld_m1", "withheld_local"] = "withheld_m1"
    verification: Literal["unverified"] = "unverified"
    reproducibility: Literal["redacted_partial"] = "redacted_partial"
    comparison_eligibility: Literal["ineligible_m1", "ineligible_local_only"] = "ineligible_m1"
    upload_status: Literal["disabled_m1", "disabled_m2"] = "disabled_m1"
    evidence: Literal["none", "measured"] = "none"
    test_only: Annotated[bool, Field(strict=True)] = False
    trials: Annotated[tuple[TrialReport, ...], Field(max_length=3)] = ()
    quality_flags: tuple[Literal["provider_failed", "cleanup_failed"], ...] = ()

    @model_validator(mode="after")
    def validate_report(self):
        if self.protocol_id == "llama_cpp_local_cpu_v1" and (
            self.model_identity != "withheld_local"
            or self.comparison_eligibility != "ineligible_local_only"
            or self.upload_status != "disabled_m2"
            or (self.outcome == "completed" and self.requested_settings.backend != "cpu")
        ):
            raise ValueError("local CPU reports require withheld identity and disabled uploads")
        if self.run_id.version != 4:
            raise ValueError("report ID must be a random UUID4")
        if [t.index for t in self.trials] != list(range(1, len(self.trials) + 1)):
            raise ValueError("trial indices must preserve attempt order")
        if len(self.trials) > self.requested_settings.trials:
            raise ValueError("too many trial attempts")
        if self.outcome == "not_run" and (self.trials or self.reason is None):
            raise ValueError("not-run reports contain no trials and need a reason")
        if self.outcome != "not_run" and not self.trials:
            raise ValueError("run outcome requires trial evidence")
        if self.trials and (
            self.trials[-1].outcome != self.outcome
            or self.trials[-1].reason != self.reason
            or any(t.outcome != "completed" for t in self.trials[:-1])
        ):
            raise ValueError("run outcome must preserve the terminal trial failure")
        observations = [item for trial in self.trials for item in trial.observations]
        has_test = any(item.source == "test_double" for item in observations)
        if has_test and not self.test_only:
            raise ValueError("test observations must remain marked test-only")
        measured = any(
            item.source == "observed" and item.value is not None for item in observations
        )
        expected = "measured" if measured and not self.test_only else "none"
        if self.evidence != expected:
            raise ValueError("evidence label must match actual observations")
        if self.outcome == "completed":
            if (
                len(self.trials) != self.requested_settings.trials
                or any(trial.outcome != "completed" for trial in self.trials)
                or self.reason is not None
            ):
                raise ValueError("completed reports require all requested trials")
        if self.hardware.memory_model == "unified" and any(
            item.metric in {MetricId.GPU_PROCESS, MetricId.GPU_DEVICE} and item.value is not None
            for item in observations
        ):
            raise ValueError("unified memory cannot be presented as dedicated VRAM")
        return self


class CapabilityReport(ClosedModel):
    agent_version: Literal[AGENT_VERSION] = AGENT_VERSION
    milestone: Literal["M1_offline_core"] = "M1_offline_core"
    runtime_adapter_available: Literal[False] = False
    uploads_enabled: Literal[False] = False
    reason: Literal["adapter_not_implemented"] = "adapter_not_implemented"
    defined_metrics: tuple[MetricId, ...] = tuple(MetricId)
