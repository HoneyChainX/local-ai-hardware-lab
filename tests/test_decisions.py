from copy import deepcopy

from lahl_simulation.agent_tools import cost_scenario, memory_estimate
from lahl_simulation.decisions import (
    ConfigurationCandidates,
    ModelCandidates,
    optimize,
    recommend,
)
from lahl_simulation.schemas import SimulationRequest
from lahl_simulation.value import CostScenario


def test_recommend_preserves_unknowns_and_order(request_data):
    known = request_data["model"]
    unknown = dict(known, kv_heads=None)
    huge = dict(known, artifact_bytes=2**40)
    request = ModelCandidates(
        configuration=request_data["configuration"],
        workload=request_data["workload"],
        models=[known, unknown, huge],
    )
    result = recommend(request)
    assert [item.disposition for item in result] == [
        "conditional_candidate",
        "needs_evidence",
        "excluded",
    ]
    assert [item.index for item in result] == [0, 1, 2]


def test_optimizer_does_not_treat_quantization_as_equivalent(request_data):
    alternative = deepcopy(request_data)
    alternative["model"]["quantization"] = "q8_0"
    request = ConfigurationCandidates(candidates=[request_data, alternative])
    result = optimize(request)
    assert result[0].comparison_group != result[1].comparison_group
    assert all(item.pareto_candidate for item in result)


def test_optimizer_excludes_unknown_and_over_budget(request_data):
    unknown = deepcopy(request_data)
    unknown["model"]["kv_heads"] = None
    too_large = deepcopy(request_data)
    too_large["model"]["artifact_bytes"] = 2**40
    result = optimize(ConfigurationCandidates(candidates=[request_data, unknown, too_large]))
    assert [item.pareto_candidate for item in result] == [True, False, False]


def test_cost_no_fabricated_performance():
    request = CostScenario(
        purchase_price="1000",
        price_date="2026-12-12",
        currency="ILS",
        average_watts="250",
        hours="100",
        tariff_per_kwh="0.6",
    )
    result = cost_scenario(request)
    assert float(result["total_cost"]) == 1015
    assert result["throughput_per_currency"] is None


def test_agent_tool_keeps_experimental_evidence(request_data):
    result = memory_estimate(SimulationRequest.model_validate(request_data))
    assert result["evidence"]["level"] == "experimental"
