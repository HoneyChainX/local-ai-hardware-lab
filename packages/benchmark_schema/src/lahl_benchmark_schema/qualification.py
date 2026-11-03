"""M2.1 private evidence contract, separate from frozen M1/M2 local reports.

This validates a claim's structure and internal consistency, not its authenticity.
Only the trusted qualification worker may label its own observations measured.
There are no free-text fields, token arrays, timestamps or machine/run identifiers.
"""

import json
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .models import ClosedModel, MetricId, PositiveCount, RunSettings, TrialReport

EVIDENCE_VERSION = "0.2.1-qualification-v1"
MAX_EVIDENCE_BYTES = 65_536
UNCERTAINTY_FLAGS = (
    "shared_virtual_cpu_variability",
    "hardware_model_withheld",
    "runner_image_and_toolchain_unpinned",
    "cold_cache_unknown",
    "partial_effective_settings",
    "rss_sampled_root_only_not_peak_or_system_ram",
    "ttft_includes_transport_and_buffering",
    "startup_includes_initialization_and_polling",
    "native_model_load_unavailable",
    "runtime_version_self_reported",
    "three_trials_no_confidence_interval",
    "instrument_accuracy_unverified",
)
VersionPart = Annotated[int, Field(strict=True, ge=0, le=65535)]
Digest = Annotated[str, Field(strict=True, min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")]
Commit = Annotated[str, Field(strict=True, min_length=40, max_length=40, pattern=r"^[0-9a-f]{40}$")]


class NumericVersion(ClosedModel):
    major: VersionPart
    minor: VersionPart
    patch: VersionPart


class QualificationEnvironment(ClosedModel):
    platform: Literal["github_hosted_ubuntu_24_04_x64"] = "github_hosted_ubuntu_24_04_x64"
    os: Literal["ubuntu_24_04"] = "ubuntu_24_04"
    architecture: Literal["x86_64"] = "x86_64"
    kernel: NumericVersion
    python: NumericVersion
    affinity_logical_cpus: Annotated[int, Field(strict=True, ge=1, le=1024)]
    page_bytes: Annotated[int, Field(strict=True, ge=4096, le=65536)]
    monotonic_resolution_ms: Annotated[float, Field(strict=True, gt=0, lt=1, allow_inf_nan=False)]
    memory_limit_bytes: Literal[3221225472] = 3221225472
    swap_limit_bytes: Literal[0] = 0
    cpu_quota_us: PositiveCount
    cpu_period_us: PositiveCount
    task_limit: Literal[128] = 128
    network: Literal["loopback_only"] = "loopback_only"

    @model_validator(mode="before")
    @classmethod
    def strict_counters(cls, value):
        if isinstance(value, dict) and any(
            key in value and type(value[key]) is not int
            for key in ("memory_limit_bytes", "swap_limit_bytes", "task_limit")
        ):
            raise ValueError("resource counters must be integers")
        return value

    @model_validator(mode="after")
    def limits(self):
        # Literal[int] alone can accept bool/float; enforce strict resource counters.
        if any(
            type(x) is not int
            for x in (self.memory_limit_bytes, self.swap_limit_bytes, self.task_limit)
        ):
            raise ValueError("resource counters must be integers")
        if self.cpu_quota_us > self.cpu_period_us or self.page_bytes & (self.page_bytes - 1):
            raise ValueError("invalid CPU quota or page size")
        return self


class QualificationSummary(ClosedModel):
    schema_version: Literal[EVIDENCE_VERSION] = EVIDENCE_VERSION
    record_kind: Literal["private_qualification_summary"] = "private_qualification_summary"
    evidence_kind: Literal["measured_observation", "simulated_fixture", "unverified_report"]
    verification: Literal["unverified"] = "unverified"
    comparison_eligibility: Literal["ineligible_qualification_only"] = (
        "ineligible_qualification_only"
    )
    publication: Literal["not_approved"] = "not_approved"
    agent_uploads: Literal["disabled"] = "disabled"
    retention: Literal["private_actions_artifact_one_day"] = "private_actions_artifact_one_day"
    agent_version: Literal["0.2.0a2"] = "0.2.0a2"
    source_schema_version: Literal["0.2.0-m2"] = "0.2.0-m2"
    protocol_id: Literal["llama_cpp_local_cpu_v1"] = "llama_cpp_local_cpu_v1"
    source_commit: Commit
    plan_sha256: Digest
    # Catalog entry, not an arbitrary local artifact name, path or private hash.
    public_model: Literal["official_qwen2_5_0_5b_instruct_q4_k_m"] = (
        "official_qwen2_5_0_5b_instruct_q4_k_m"
    )
    model_revision: Literal["9217f5db79a29953eb74d5343926648285ec7e67"] = (
        "9217f5db79a29953eb74d5343926648285ec7e67"
    )
    model_sha256: Literal["74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"] = (
        "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
    )
    model_license: Literal["Apache-2.0"] = "Apache-2.0"
    requested_settings: RunSettings
    environment: QualificationEnvironment
    trials: Annotated[tuple[TrialReport, ...], Field(min_length=3, max_length=3)]
    uncertainty_flags: tuple[
        Literal[
            "shared_virtual_cpu_variability",
            "hardware_model_withheld",
            "runner_image_and_toolchain_unpinned",
            "cold_cache_unknown",
            "partial_effective_settings",
            "rss_sampled_root_only_not_peak_or_system_ram",
            "ttft_includes_transport_and_buffering",
            "startup_includes_initialization_and_polling",
            "native_model_load_unavailable",
            "runtime_version_self_reported",
            "three_trials_no_confidence_interval",
            "instrument_accuracy_unverified",
        ],
        ...,
    ]
    cleanup: Literal["owned_processes_not_running"] = "owned_processes_not_running"

    @model_validator(mode="after")
    def scientific_contract(self):
        if self.requested_settings != RunSettings():
            raise ValueError("qualification workload must match the fixed plan")
        if self.uncertainty_flags != UNCERTAINTY_FLAGS:
            raise ValueError("all uncertainty disclosures are required in canonical order")
        if [t.index for t in self.trials] != [1, 2, 3]:
            raise ValueError("trial order or attempts missing")
        for trial in self.trials:
            if (
                trial.outcome != "completed"
                or trial.effective_settings is not None
                or trial.runtime is None
                or trial.runtime_counters is None
                or trial.quality_flags != ("partial_effective_settings", "cold_cache_unknown")
            ):
                raise ValueError("complete trials and partial settings disclosure required")
            runtime, counters = trial.runtime, trial.runtime_counters
            if (
                runtime.effective_context_tokens != 4096
                or runtime.effective_slots != 1
                or runtime.effective_output_limit != 128
                or runtime.effective_speculation != "disabled"
            ):
                raise ValueError("observed runtime settings differ from the fixed workload")
            if (
                counters.prompt_n,
                counters.predicted_n,
                counters.cache_n,
                counters.decode_steps,
            ) != (512, 128, 0, 127):
                raise ValueError("actual native counters differ from the fixed workload")
            metrics = {m.metric: m for m in trial.observations}
            if set(metrics) != set(MetricId):
                raise ValueError("all measured and unavailable metrics must be explicit")
            for metric in (
                MetricId.PROMPT_RATE,
                MetricId.GENERATION_RATE,
                MetricId.TTFT,
                MetricId.STARTUP,
                MetricId.RAM_RSS,
            ):
                item = metrics[metric]
                if item.status != "valid" or item.value is None or item.value <= 0:
                    raise ValueError("required observations missing")
                expected = (
                    "test_double" if self.evidence_kind == "simulated_fixture" else "observed"
                )
                if item.source != expected:
                    raise ValueError("fixture and observation provenance must never be mixed")
                if item.unit == "tokens_per_second":
                    # M2 emits phase-specific counter snapshots: prompt metrics
                    # omit decode duration; generation metrics omit prefill
                    # duration. Compare each supplied counter with the full trial
                    # snapshot without inventing values for the other phase.
                    # MetricObservation already requires the relevant count,
                    # duration, cache policy and rate arithmetic for each metric.
                    for field in type(counters).model_fields:
                        value = getattr(item.counters, field)
                        if value is not None and value != getattr(counters, field):
                            raise ValueError("rate counters disagree with the trial counters")
            for metric in (MetricId.TTFT, MetricId.STARTUP):
                if metrics[metric].clock.resolution_ms != self.environment.monotonic_resolution_ms:
                    raise ValueError("client clock metadata differs from the observed environment")
            rss = metrics[MetricId.RAM_RSS]
            if (
                rss.method != "linux_proc_stat_rss"
                or rss.sampling is None
                or rss.sampling.requested_interval_ms != 100
                or rss.sampling.maximum_gap_ms
                > rss.sampling.window_end_ms - rss.sampling.window_start_ms
                or rss.value % self.environment.page_bytes != 0
                or set(rss.quality_flags)
                != {"sampled_maximum"}
                | ({"coverage_gap"} if rss.sampling.missing_samples else set())
            ):
                raise ValueError("RSS method, page accounting or sampling flags disagree")
            if metrics[MetricId.MODEL_LOAD].status != "unavailable":
                raise ValueError("native model-load time is unavailable")
            if any(
                metrics[m].status != "not_applicable"
                for m in (MetricId.GPU_PROCESS, MetricId.GPU_DEVICE, MetricId.GPU_RESOURCE)
            ):
                raise ValueError("GPU metrics are not applicable to this CPU-only profile")
        return self


class EvidenceError(ValueError):
    """Only static error codes cross the reporting boundary."""


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise EvidenceError("invalid_qualification_summary")
        result[key] = value
    return result


def summary_bytes(summary: QualificationSummary) -> bytes:
    try:
        checked = QualificationSummary.model_validate(summary)
        body = json.dumps(
            checked.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
        if len(body) > MAX_EVIDENCE_BYTES:
            raise ValueError("oversize")
        return body
    except (ValueError, TypeError, RecursionError):
        raise EvidenceError("invalid_qualification_summary") from None


def parse_summary(body: bytes) -> QualificationSummary:
    try:
        if type(body) is not bytes or len(body) > MAX_EVIDENCE_BYTES:
            raise ValueError("oversize")
        data = json.loads(
            body,
            object_pairs_hook=_pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(ValueError()),
        )
        summary = QualificationSummary.model_validate(data)
        summary_bytes(summary)  # Revalidation also covers nested constructed instances.
        return summary
    except (ValueError, TypeError, RecursionError):
        raise EvidenceError("invalid_qualification_summary") from None
