"""Stateless developer interfaces over the existing analytical estimator."""

from .estimator import estimate
from .schemas import CompareRequest, Estimate, SimulationRequest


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
