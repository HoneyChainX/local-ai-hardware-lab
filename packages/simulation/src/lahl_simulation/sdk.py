"""Stateless developer interfaces over the existing analytical estimator."""

from .estimator import estimate
from .schemas import CompareRequest, Compatibility, Estimate, Fit, Schema, SimulationRequest


def compare(request: CompareRequest) -> list[Estimate]:
    """Estimate candidates in input order, under the same model and workload."""
    return [
        estimate(
            SimulationRequest(
                configuration=configuration, model=request.model, workload=request.workload
            )
        )
        for configuration in request.configurations
    ]


class CompatibilityResult(Schema):
    estimator_version: str
    compatibility: Compatibility
    theoretical_fit: Fit
    fit_state: str
    missing_fields: list[str]
    evidence: str = "experimental"
    saved: bool = False


def assess_compatibility(request: SimulationRequest) -> CompatibilityResult:
    """Summarize the existing estimator; no database or runtime execution."""
    result = estimate(request)
    return CompatibilityResult(
        estimator_version=result.estimator_version,
        compatibility=result.compatibility,
        theoretical_fit=result.theoretical_fit,
        fit_state=result.fit_state,
        missing_fields=result.missing_fields,
    )
