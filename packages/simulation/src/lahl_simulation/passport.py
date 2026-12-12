"""Workload-specific hardware passport; no universal AI readiness score."""

from typing import Literal

from .estimator import estimate
from .schemas import ByteRange, Fit, MemoryBudget, Schema, SimulationRequest


class ResourceSummary(Schema):
    used: bool
    capacity_bytes: int | None
    required_bytes: ByteRange | None
    fit: Fit
    shortfall_lower_bytes: int | None
    shortfall_upper_bytes: int | None


def summarize_resource(budget: MemoryBudget) -> ResourceSummary:
    lower = upper = None
    if budget.used and budget.capacity_bytes is not None and budget.required_bytes is not None:
        lower = max(0, budget.required_bytes.lower - budget.capacity_bytes)
        upper = max(0, budget.required_bytes.upper - budget.capacity_bytes)
    return ResourceSummary(
        used=budget.used,
        capacity_bytes=budget.capacity_bytes,
        required_bytes=budget.required_bytes,
        fit=budget.fit,
        shortfall_lower_bytes=lower,
        shortfall_upper_bytes=upper,
    )


class HardwarePassport(Schema):
    schema_version: Literal["1"] = "1"
    estimator_version: str
    hardware_origin: Literal["synthetic", "user_supplied"]
    model_origin: Literal["synthetic", "user_supplied"]
    runtime_origin: Literal["synthetic", "user_supplied"]
    context_tokens: int
    concurrent_requests: int
    ram: ResourceSummary
    gpu: ResourceSummary
    theoretical_fit: Fit
    compatibility_status: Literal["documented", "unsupported", "unknown"]
    readiness: Literal[
        "conditional_fit", "memory_shortfall", "unsupported", "needs_evidence"
    ]
    missing_fields: list[str]
    compatibility_reasons: list[str]
    review_steps: list[str]
    evidence: Literal["experimental"] = "experimental"
    verified_execution: Literal[False] = False
    saved: Literal[False] = False


def build_passport(request: SimulationRequest) -> HardwarePassport:
    """Summarize a declared workload, omitting arbitrary labels and identifiers."""
    result = estimate(request)
    if result.compatibility.status == "unsupported":
        readiness = "unsupported"
    elif result.theoretical_fit == "exceeds":
        readiness = "memory_shortfall"
    elif result.fit_state in {"supported", "supported_with_offload"}:
        readiness = "conditional_fit"
    else:
        readiness = "needs_evidence"

    steps = []
    if result.missing_fields:
        steps.append("Resolve missing metadata and memory assumptions before choosing hardware.")
    if result.compatibility.status != "documented":
        steps.append("Review runtime, build, device and artifact compatibility separately.")
    if result.gpu.used and result.gpu.fit in {"exceeds", "borderline"}:
        steps.append("Review the GPU memory budget and possible workload changes.")
    if result.ram.fit in {"exceeds", "borderline"}:
        steps.append("Review the system RAM budget and possible workload changes.")
    if result.theoretical_fit == "unknown":
        steps.append("Unknown memory requirements are not a confirmed fit or shortfall.")
    steps.append("Qualify actual execution before making performance or purchase claims.")
    return HardwarePassport(
        estimator_version=result.estimator_version,
        hardware_origin=request.configuration.hardware.provenance.origin,
        model_origin=request.model.provenance.origin,
        runtime_origin=request.configuration.runtime.provenance.origin,
        context_tokens=request.workload.context_tokens,
        concurrent_requests=request.workload.concurrent_requests,
        ram=summarize_resource(result.ram),
        gpu=summarize_resource(result.gpu),
        theoretical_fit=result.theoretical_fit,
        compatibility_status=result.compatibility.status,
        readiness=readiness,
        missing_fields=result.missing_fields,
        compatibility_reasons=result.compatibility.reasons,
        review_steps=steps,
    )
