from copy import deepcopy

import pytest
from lahl_catalog import load_examples
from lahl_simulation import SimulationRequest, estimate
from pydantic import ValidationError

G = 2**30


def changed(data, **updates):
    data = deepcopy(data)
    for path, value in updates.items():
        target = data
        keys = path.split(".")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return SimulationRequest.model_validate(data)


@pytest.mark.parametrize("heads,expected", [(32, 2 * G), (8, G // 2), (1, G // 16)])
def test_mha_gqa_mqa_known_kv_bytes(request_data, heads, expected):
    result = estimate(changed(request_data, **{"model.kv_heads": heads}))
    assert result.kv_cache_bytes == expected
    assert result.gpu.components["kv_cache"].lower == expected


def test_estimate_deterministic_and_experimental(simulation_request):
    first = estimate(simulation_request)
    assert first.model_dump() == estimate(simulation_request).model_dump()
    assert first.evidence.level == "experimental"
    assert first.fit_state == "supported"
    assert first.compatibility.status == "documented"
    assert "tokens_per_second" not in first.model_dump_json()
    assert "accuracy" not in first.model_dump_json()


@pytest.mark.parametrize("dtype,multiplier", [("f16", 1), ("bf16", 1), ("f32", 2)])
def test_unquantized_kv_dtypes(request_data, dtype, multiplier):
    assert estimate(changed(request_data, **{"model.kv_dtype": dtype})).kv_cache_bytes == (
        G // 2 * multiplier
    )


def test_q4_vs_q8_uses_actual_sizes_not_parameter_bits(request_data):
    q4 = estimate(changed(request_data, **{"model.parameter_count": 8_000_000_000}))
    q8 = estimate(
        changed(
            request_data,
            **{
                "model.quantization": "q8_0",
                "model.artifact_bytes": 7 * G,
                "model.parameter_count": 8_000_000_000,
            },
        )
    )
    assert q8.gpu.components["weights"].lower - q4.gpu.components["weights"].lower == 3 * G
    assert q8.gpu.required_bytes.upper - q4.gpu.required_bytes.upper == 3 * G
    assert q8.kv_cache_bytes == q4.kv_cache_bytes


def test_context_doubling_and_slots_scale_kv_not_weights(request_data):
    first = estimate(SimulationRequest.model_validate(request_data))
    doubled = estimate(changed(request_data, **{"workload.context_tokens": 8192}))
    concurrent = estimate(changed(request_data, **{"workload.concurrent_requests": 3}))
    assert doubled.kv_cache_bytes == first.kv_cache_bytes * 2
    assert concurrent.kv_cache_bytes == first.kv_cache_bytes * 3
    assert doubled.gpu.components["weights"] == first.gpu.components["weights"]
    assert doubled.gpu.required_bytes.upper - first.gpu.required_bytes.upper == G // 2


def test_batch_and_input_output_counts_do_not_multiply_reserved_kv(request_data):
    first = estimate(SimulationRequest.model_validate(request_data))
    other = estimate(
        changed(
            request_data,
            **{
                "workload.batch_tokens": 1024,
                "workload.microbatch_tokens": 256,
                "workload.input_tokens": 1024,
                "workload.output_tokens": 512,
            },
        )
    )
    assert first.kv_cache_bytes == other.kv_cache_bytes
    assert any("buffer" in assumption for assumption in other.assumptions)


def test_split_conserves_weights_and_places_kv_in_ram():
    request = SimulationRequest.model_validate(load_examples()[1]["request"])
    result = estimate(request)
    assert result.fit_state == "supported_with_offload"
    assert result.gpu.components["weights"].lower == 3 * G
    assert result.ram.components["weights"].lower == G
    assert result.ram.components["kv_cache"].lower == G // 2
    assert result.gpu.components["kv_cache"].lower == 0
    assert any("hypothetical" in warning for warning in result.warnings)


def test_cpu_only_needs_no_gpu_budget_or_assumptions():
    data = load_examples()[2]["request"]
    data["configuration"]["memory"].update(
        gpu_compute=None,
        gpu_runtime=None,
        gpu_headroom=None,
    )
    result = estimate(SimulationRequest.model_validate(data))
    assert result.fit_state == "supported"
    assert result.gpu.required_bytes.upper == 0
    assert result.ram.components["weights"].lower == 8 * G


@pytest.mark.parametrize("capacity_field", ["ram_bytes", "gpu.usable_vram_bytes"])
def test_gpu_and_ram_are_independent_constraints(request_data, capacity_field):
    capacity = G // 4
    result = estimate(
        changed(
            request_data,
            **{
                f"configuration.hardware.{capacity_field}": capacity,
            },
        )
    )
    assert result.fit_state == "unlikely"
    assert result.theoretical_fit == "exceeds"


def test_headroom_exact_boundary_and_borderline(request_data):
    original = estimate(SimulationRequest.model_validate(request_data))
    required = original.gpu.required_bytes
    fits = estimate(
        changed(
            request_data,
            **{
                "configuration.hardware.gpu.usable_vram_bytes": required.upper,
            },
        )
    )
    borderline = estimate(
        changed(
            request_data,
            **{
                "configuration.hardware.gpu.usable_vram_bytes": required.upper - 1,
            },
        )
    )
    exceeds = estimate(
        changed(
            request_data,
            **{
                "configuration.hardware.gpu.usable_vram_bytes": required.lower - 1,
            },
        )
    )
    assert fits.gpu.fit == "fits"
    assert fits.gpu.remaining_bytes.lower == 0
    assert borderline.gpu.fit == "borderline"
    assert borderline.fit_state == "unknown_unsupported"
    assert exceeds.gpu.fit == "exceeds"
    assert required.upper - original.gpu.allocation_bytes.upper == G


@pytest.mark.parametrize(
    "field",
    [
        "model.artifact_bytes",
        "model.layers",
        "model.kv_heads",
        "model.head_dim",
        "model.revision",
        "configuration.hardware.ram_bytes",
        "configuration.runtime.version",
        "configuration.memory.ram_process",
        "configuration.memory.gpu_runtime",
    ],
)
def test_missing_metadata_is_explicit_unknown(request_data, field):
    result = estimate(changed(request_data, **{field: None}))
    assert field in result.missing_fields
    assert result.fit_state == "unknown_unsupported"
    if field in {"model.layers", "model.kv_heads", "model.head_dim"}:
        assert result.kv_cache_bytes is None
        assert result.gpu.components["kv_cache"] is None
    if field == "configuration.memory.ram_process":
        assert result.ram.required_bytes is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("configuration.runtime.backend", "vllm"),
        ("configuration.runtime.version", "unrecognized"),
        ("model.attention_variant", "sliding_window"),
        ("model.attention_variant", "mla"),
        ("model.kv_dtype", "q8_0"),
        ("configuration.hardware.os", "macos"),
        ("configuration.hardware.gpu.memory_kind", "shared"),
        ("configuration.hardware.gpu.vendor", "amd"),
        ("configuration.hardware.gpu.architecture", "unrecognized"),
    ],
)
def test_unmodeled_combinations_are_not_silently_supported(request_data, field, value):
    result = estimate(changed(request_data, **{field: value}))
    assert result.fit_state == "unknown_unsupported"
    assert result.compatibility.status in {"unknown", "unsupported"}
    if field in {"model.attention_variant", "model.kv_dtype"}:
        assert result.kv_cache_bytes is None
    if value == "shared":
        assert result.gpu.capacity_bytes is None


def test_no_gpu_and_cpu_runtime_cannot_fulfill_gpu_allocation(request_data):
    result = estimate(
        changed(
            request_data,
            **{
                "configuration.hardware.gpu": None,
                "configuration.runtime.device": "cpu",
            },
        )
    )
    assert result.compatibility.status == "unsupported"
    assert result.fit_state == "unknown_unsupported"


@pytest.mark.parametrize("weights", ["split", "cpu"])
def test_gpu_kv_without_full_gpu_weights_is_not_assumed_operational(weights):
    data = load_examples()[1]["request"]
    if weights == "cpu":
        data["configuration"]["placement"]["weights"] = "cpu"
        data["configuration"]["placement"].pop("gpu_weight_bytes")
    result = estimate(changed(data, **{"configuration.placement.kv_cache": "gpu"}))
    assert result.theoretical_fit == "fits"
    assert result.fit_state == "unknown_unsupported"


def test_moe_stored_bytes_are_not_reduced_to_active_parameters(request_data):
    result = estimate(
        changed(
            request_data,
            **{
                "model.parameter_count": 8_000_000_000,
                "model.active_parameters": 1_000_000_000,
            },
        )
    )
    assert result.gpu.components["weights"].lower == 4 * G


@pytest.mark.parametrize(
    "updates",
    [
        {"model.artifact_bytes": -1},
        {"model.layers": 0},
        {"model.artifact_bytes": 0},
        {"model.kv_heads": 33},
        {"model.kv_heads": 3},
        {"workload.context_tokens": 10},
        {"workload.microbatch_tokens": 1024},
        {"workload.concurrent_requests": 0},
        {"workload.context_tokens": True},
        {"configuration.memory.gpu_compute": {"lower": 10, "upper": 9}},
        {"configuration.placement.weights": "split"},
        {
            "configuration.placement.weights": "split",
            "configuration.placement.gpu_weight_bytes": 5 * G,
        },
    ],
)
def test_invalid_inputs_rejected(request_data, updates):
    with pytest.raises(ValidationError):
        changed(request_data, **updates)


def test_all_examples_synthetic_and_have_no_benchmarks():
    for example in load_examples():
        request = SimulationRequest.model_validate(example["request"])
        assert request.model.provenance.origin == "synthetic"
        assert request.configuration.hardware.provenance.origin == "synthetic"
        assert request.configuration.runtime.provenance.origin == "synthetic"
        assert estimate(request).evidence.level == "experimental"
        assert "benchmark" not in example
