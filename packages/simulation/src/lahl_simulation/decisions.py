"""Memory-fit decisions over explicitly supplied candidates, not quality predictions."""

from typing import Annotated, Literal

from pydantic import Field

from .estimator import estimate
from .schemas import Configuration, ModelArtifact, Schema, SimulationRequest, Workload
from .sdk import CompatibilityResult, assess_compatibility


class ModelCandidates(Schema):
    configuration: Configuration
    workload: Workload
    models: Annotated[list[ModelArtifact], Field(min_length=1, max_length=32)]


class ModelDecision(Schema):
    index: int
    model: ModelArtifact
    disposition: Literal["conditional_candidate", "excluded", "needs_evidence", "invalid"]
    assessment: CompatibilityResult | None = None


def recommend(request: ModelCandidates) -> list[ModelDecision]:
    """Classify in input order; do not rank model quality, speed, or suitability for a task."""
    results = []
    for index, model in enumerate(request.models):
        try:
            candidate = SimulationRequest(
                configuration=request.configuration, model=model, workload=request.workload
            )
        except ValueError:
            results.append(ModelDecision(index=index, model=model, disposition="invalid"))
            continue
        result = assess_compatibility(candidate)
        disposition = "needs_evidence"
        if result.compatibility.status == "unsupported" or result.theoretical_fit == "exceeds":
            disposition = "excluded"
        elif (
            result.compatibility.status == "documented"
            and result.theoretical_fit == "fits"
            and result.fit_state in {"supported", "supported_with_offload"}
        ):
            disposition = "conditional_candidate"
        results.append(
            ModelDecision(index=index, model=model, disposition=disposition, assessment=result)
        )
    return results


class ConfigurationCandidates(Schema):
    candidates: Annotated[list[SimulationRequest], Field(min_length=1, max_length=32)]


class ConfigurationDecision(Schema):
    index: int
    context_tokens: int
    gpu_required_upper: int | None
    ram_required_upper: int | None
    fit_state: str
    comparison_group: int
    pareto_candidate: bool = False
    evidence: Literal["experimental"] = "experimental"
    assessment: CompatibilityResult


def _group(request: SimulationRequest) -> tuple:
    # Compare context and memory only within the same artifact, device, runtime and
    # workload requirements. Do not treat different quantizations as equal quality.
    workload = request.workload
    return (
        request.model.model_dump_json(),
        request.configuration.hardware.model_dump_json(),
        request.configuration.runtime.model_dump_json(),
        workload.input_tokens,
        workload.output_tokens,
        workload.concurrent_requests,
        workload.batch_tokens,
        workload.microbatch_tokens,
    )


def optimize(request: ConfigurationCandidates) -> list[ConfigurationDecision]:
    """Return a conditional memory/context Pareto frontier within comparable groups."""
    groups: dict[tuple, int] = {}
    decisions = []
    for index, candidate in enumerate(request.candidates):
        result = estimate(candidate)
        key = _group(candidate)
        group = groups.setdefault(key, len(groups))
        gpu = result.gpu.required_bytes
        ram = result.ram.required_bytes
        decisions.append(
            ConfigurationDecision(
                index=index,
                context_tokens=candidate.workload.context_tokens,
                gpu_required_upper=None if gpu is None else gpu.upper,
                ram_required_upper=None if ram is None else ram.upper,
                fit_state=result.fit_state,
                comparison_group=group,
                assessment=CompatibilityResult(
                    estimator_version=result.estimator_version,
                    compatibility=result.compatibility,
                    theoretical_fit=result.theoretical_fit,
                    fit_state=result.fit_state,
                    missing_fields=result.missing_fields,
                ),
            )
        )

    def eligible(item):
        return (
            item.fit_state in {"supported", "supported_with_offload"}
            and item.gpu_required_upper is not None
            and item.ram_required_upper is not None
        )

    def dominates(a, b):
        if a.comparison_group != b.comparison_group:
            return False
        x = (a.context_tokens, -a.gpu_required_upper, -a.ram_required_upper)
        y = (b.context_tokens, -b.gpu_required_upper, -b.ram_required_upper)
        return all(i >= j for i, j in zip(x, y, strict=True)) and x != y

    valid = [item for item in decisions if eligible(item)]
    return [
        item.model_copy(
            update={
                "pareto_candidate": eligible(item)
                and not any(dominates(other, item) for other in valid)
            }
        )
        for item in decisions
    ]
