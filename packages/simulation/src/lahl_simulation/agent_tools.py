"""Bounded, offline tool functions suitable for an optional MCP transport."""

from .decisions import ConfigurationCandidates, ModelCandidates, optimize, recommend
from .estimator import estimate
from .schemas import CompareRequest, SimulationRequest
from .sdk import assess_compatibility, compare
from .value import CostScenario, ownership_cost


def memory_estimate(request: SimulationRequest) -> dict:
    return estimate(request).model_dump(mode="json")


def compare_hardware(request: CompareRequest) -> list[dict]:
    return [item.model_dump(mode="json") for item in compare(request)]


def compatibility(request: SimulationRequest) -> dict:
    return assess_compatibility(request).model_dump(mode="json")


def model_candidates(request: ModelCandidates) -> list[dict]:
    return [item.model_dump(mode="json") for item in recommend(request)]


def configuration_candidates(request: ConfigurationCandidates) -> list[dict]:
    return [item.model_dump(mode="json") for item in optimize(request)]


def cost_scenario(request: CostScenario) -> dict:
    return ownership_cost(request).model_dump(mode="json")
