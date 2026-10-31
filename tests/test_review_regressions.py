"""Regression reproducers from technical/scientific review of d0ecc11."""

import pytest
from lahl_catalog import load_examples
from lahl_simulation import SimulationRequest, estimate
from pydantic import ValidationError


def test_non_aligned_llama_context_budgets_allocated_cells(request_data):
    request_data["workload"]["context_tokens"] = 4097
    result = estimate(SimulationRequest.model_validate(request_data))
    # 32 layers, 8 KV heads, head dim 128, f16 K and V; ceil(4097/256)*256.
    assert result.kv_cache_bytes == 570_425_344


@pytest.mark.parametrize(
    "heads,baseline,padded",
    [
        (32, 2_148_007_936, 2_281_701_376),
        (8, 537_001_984, 570_425_344),
        (1, 67_125_248, 71_303_168),
    ],
)
def test_padded_mha_gqa_mqa_and_concurrent_slots(request_data, heads, baseline, padded):
    request_data["workload"].update(context_tokens=4097, concurrent_requests=3)
    request_data["model"]["kv_heads"] = heads
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.kv_cache_baseline_bytes == 3 * baseline
    assert result.kv_cache_bytes == 3 * padded
    assert result.allocated_context_tokens_per_request == 4352


def test_padding_prevents_false_positive_fit_at_capacity(request_data):
    request_data["workload"]["context_tokens"] = 4097
    for bounds in request_data["configuration"]["memory"].values():
        bounds["lower"] = bounds["upper"]
    request_data["configuration"]["hardware"]["gpu"]["usable_vram_bytes"] = (
        4 * 2**30 + 537_001_984 + 2**30 + 2**29 + 2**30
    )
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.gpu.fit == "exceeds"
    assert result.fit_state == "unlikely"


def test_unknown_cache_layout_does_not_make_upper_bound_a_definite_failure(request_data):
    request_data["workload"].update(context_tokens=4097, concurrent_requests=3)
    for bounds in request_data["configuration"]["memory"].values():
        bounds["lower"] = bounds["upper"]
    # Unified cache: ceil(4097*3/256)*256 = 12544 tokens.
    lower = 12_544 * 131_072
    request_data["configuration"]["hardware"]["gpu"]["usable_vram_bytes"] = (
        4 * 2**30 + lower + 2**30 + 2**29 + 2**30 + 1
    )
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.kv_cache_allocation_bytes.lower == lower
    assert result.kv_cache_allocation_bytes.upper == 570_425_344 * 3
    assert result.gpu.fit == "borderline"
    assert result.fit_state == "unknown_unsupported"


def test_full_gpu_weights_with_cpu_kv_retains_offload_state(request_data):
    request_data["configuration"]["placement"]["kv_cache"] = "cpu"
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.fit_state == "supported_with_offload"
    assert result.ram.components["kv_cache"].lower == 536_870_912


def test_cpu_allocation_is_not_labeled_gpu_offload(request_data):
    request_data["configuration"]["placement"].update(weights="cpu", kv_cache="cpu")
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.fit_state == "supported"
    assert result.gpu.required_bytes.upper == 0


def test_cpu_placement_preserves_the_declared_gpu_capacity(request_data):
    request_data["configuration"]["placement"].update(weights="cpu", kv_cache="cpu")
    request_data["configuration"]["runtime"]["device"] = "cpu"
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.gpu.capacity_bytes == 12 * 2**30
    assert result.gpu.used is False
    assert result.gpu.required_bytes.upper == 0


@pytest.mark.parametrize("slots,status", [(256, "documented"), (257, "unsupported")])
def test_pinned_runtime_sequence_limit_is_not_confused_with_memory_fit(request_data, slots, status):
    request_data["model"].update(layers=1, kv_heads=1)
    request_data["workload"].update(
        context_tokens=256,
        input_tokens=0,
        output_tokens=1,
        batch_tokens=128,
        microbatch_tokens=64,
        concurrent_requests=slots,
    )
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.theoretical_fit == "fits"
    assert result.compatibility.status == status
    if slots == 257:
        assert result.fit_state == "unknown_unsupported"


def test_zero_headroom_is_explicit_and_not_replaced_by_a_default(request_data):
    request_data["configuration"]["memory"]["gpu_headroom"] = {"lower": 0, "upper": 0}
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.gpu.required_bytes == result.gpu.allocation_bytes


def test_hypothetical_byte_split_does_not_establish_support():
    result = estimate(SimulationRequest.model_validate(load_examples()[1]["request"]))
    assert result.theoretical_fit == "fits"
    assert result.fit_state == "unknown_unsupported"


def test_missing_vendor_is_unknown_not_incompatible(request_data):
    request_data["configuration"]["hardware"]["gpu"]["vendor"] = None
    result = estimate(SimulationRequest.model_validate(request_data))
    assert result.compatibility.status == "unknown"


@pytest.mark.parametrize("bad_label", ["bad\x00label", "bad\ud800label"])
def test_postgres_incompatible_text_rejected_before_storage(request_data, bad_label):
    request_data["model"]["label"] = bad_label
    with pytest.raises(ValidationError):
        SimulationRequest.model_validate(request_data)


def test_unbounded_overhead_rejected(request_data):
    request_data["configuration"]["memory"]["ram_process"] = {
        "lower": 10**100,
        "upper": 10**100,
    }
    with pytest.raises(ValidationError):
        SimulationRequest.model_validate(request_data)


def test_derived_kv_bytes_remain_representable_in_browser(request_data):
    request_data["model"].update(
        layers=1_000_000, kv_heads=1_000_000, attention_heads=1_000_000, head_dim=1_000_000
    )
    with pytest.raises(ValidationError):
        SimulationRequest.model_validate(request_data)
