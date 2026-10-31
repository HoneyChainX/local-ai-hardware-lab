"""Assumption-based budgeting, deliberately independent of API and database state."""

from .schemas import (
    ByteRange,
    Compatibility,
    Estimate,
    Evidence,
    Fit,
    MemoryBudget,
    RemainingRange,
    SimulationRequest,
)

ESTIMATOR_VERSION = "0.1.1"
RUNTIME_VERSION = "v0.8.0"
RUNTIME_COMMIT = "8642541b255bfb5dc39cd351a178be09013a55d6"
SOURCE_ROOT = f"https://github.com/ggml-org/llama.cpp/blob/{RUNTIME_COMMIT}"
SOURCES = [
    f"{SOURCE_ROOT}/docs/build.md",
    f"{SOURCE_ROOT}/tools/server/README.md",
    f"{SOURCE_ROOT}/src/llama-context.cpp",
    f"{SOURCE_ROOT}/src/llama-kv-cache.cpp",
    f"{SOURCE_ROOT}/src/llama-cparams.h",
]
DTYPE_BYTES = {"f16": 2, "bf16": 2, "f32": 4}


def _normal(value: str | None) -> str:
    return (value or "").lower()


def _exact(value: int | None) -> ByteRange | None:
    return None if value is None else ByteRange(lower=value, upper=value)


def _sum(parts: list[ByteRange | None]) -> ByteRange | None:
    if any(part is None for part in parts):
        return None
    return ByteRange(
        lower=sum(part.lower for part in parts),
        upper=sum(part.upper for part in parts),
    )


def _budget(capacity: int | None, parts: dict[str, ByteRange | None], *, used=True) -> MemoryBudget:
    allocation = _sum([value for name, value in parts.items() if name != "headroom"])
    required = _sum(list(parts.values()))
    remaining = None
    fit: Fit = "unknown"
    if capacity is not None and required is not None:
        remaining = RemainingRange(lower=capacity - required.upper, upper=capacity - required.lower)
        if required.upper <= capacity:
            fit = "fits"
        elif required.lower > capacity:
            fit = "exceeds"
        else:
            fit = "borderline"
    if not used:
        fit = "fits"  # Zero allocation needs no device; capacity remains a separate fact.
    return MemoryBudget(
        used=used,
        capacity_bytes=capacity,
        components=parts,
        allocation_bytes=allocation,
        required_bytes=required,
        remaining_bytes=remaining,
        fit=fit,
    )


def _compatibility(request: SimulationRequest) -> Compatibility:
    config, model = request.configuration, request.model
    hw, runtime, placement = config.hardware, config.runtime, config.placement
    unknown: list[str] = []
    unsupported: list[str] = []
    if _normal(runtime.backend) != "llama.cpp":
        unknown.append("Only llama.cpp has a compatibility rule in this release.")
    if runtime.version not in (RUNTIME_VERSION, RUNTIME_COMMIT):
        unknown.append(f"Only llama.cpp {RUNTIME_VERSION} is documented by the initial rule.")
    if (
        _normal(runtime.backend) == "llama.cpp"
        and runtime.version in (RUNTIME_VERSION, RUNTIME_COMMIT)
        and request.workload.concurrent_requests > 256
    ):
        unsupported.append("Pinned llama.cpp limits n_seq_max to 256 concurrent sequence slots.")
    if _normal(hw.os) != "linux" or _normal(hw.cpu_architecture) != "x86_64":
        unknown.append("The initial operational rule covers Linux x86_64 only.")
    if _normal(model.architecture) != "llama" or _normal(model.format) != "gguf":
        unknown.append("The initial model compatibility rule covers Llama GGUF artifacts only.")
    if _normal(model.quantization) not in {"q4_0", "q8_0", "f16", "f32", "bf16"}:
        unknown.append("This weight quantization is outside the initial compatibility rule.")
    if _normal(model.attention_variant) != "full":
        unknown.append("Only full transformer attention has a KV-cache model.")
    if _normal(model.kv_dtype) not in DTYPE_BYTES:
        unknown.append("Only unquantized f16, bf16, and f32 KV caches are modeled.")
    gpu_used = placement.weights != "cpu" or placement.kv_cache == "gpu"
    if runtime.device == "cpu" and gpu_used:
        unsupported.append("The CPU runtime cannot satisfy a requested GPU allocation.")
    if runtime.device == "cuda":
        gpu = hw.gpu
        if gpu is None:
            unknown.append("CUDA compatibility is unknown without a GPU profile.")
        else:
            if gpu.vendor is None:
                unknown.append("CUDA compatibility is unknown without a GPU vendor.")
            elif _normal(gpu.vendor) != "nvidia":
                unsupported.append("The CUDA compatibility rule requires NVIDIA hardware.")
            if gpu.memory_kind != "dedicated":
                unknown.append("Shared/unified memory is not modeled as independent VRAM and RAM.")
            if _normal(gpu.architecture) not in {"ampere", "ada"}:
                unknown.append("Only Ampere and Ada are covered by the initial CUDA device rule.")
    if placement.weights != "gpu" and placement.kv_cache == "gpu":
        unknown.append(
            "A whole GPU KV cache without full GPU weights is not mapped to backend layer "
            "placement; use CPU KV for the modeled CPU or split-weight scenario."
        )
    if placement.weights == "split":
        unknown.append(
            "A weight-byte split does not establish a realizable tensor/layer allocation. "
            "Operational support remains unknown without backend-specific placement evidence."
        )
    status = "unsupported" if unsupported else "unknown" if unknown else "documented"
    reasons = unsupported + unknown
    if status == "documented":
        reasons.append(
            "Upstream documents the runtime capabilities; this computer, build, driver, "
            "artifact, and requested allocation have not been executed or verified."
        )
    return Compatibility(status=status, reasons=reasons, sources=SOURCES)


def estimate(request: SimulationRequest) -> Estimate:
    config, model, workload = request.configuration, request.model, request.workload
    hw, placement, memory = config.hardware, config.placement, config.memory
    missing: list[str] = []
    warnings: list[str] = []

    def require(prefix: str, obj, names: tuple[str, ...]):
        missing.extend(f"{prefix}.{name}" for name in names if getattr(obj, name) is None)

    require(
        "model",
        model,
        (
            "revision",
            "architecture",
            "format",
            "quantization",
            "artifact_bytes",
            "layers",
            "kv_heads",
            "head_dim",
            "attention_variant",
            "kv_dtype",
        ),
    )
    require("configuration.hardware", hw, ("os", "cpu", "cpu_architecture", "ram_bytes"))
    require("configuration.runtime", config.runtime, ("backend", "version"))
    require("configuration.memory", memory, ("ram_process", "ram_runtime", "ram_headroom"))
    gpu_used = placement.weights != "cpu" or placement.kv_cache == "gpu"
    if gpu_used or config.runtime.device == "cuda":
        if hw.gpu is None:
            missing.append("configuration.hardware.gpu")
        else:
            require(
                "configuration.hardware.gpu",
                hw.gpu,
                (
                    "vendor",
                    "architecture",
                    "usable_vram_bytes",
                ),
            )
    if gpu_used:
        require("configuration.memory", memory, ("gpu_compute", "gpu_runtime", "gpu_headroom"))

    dtype_bytes = DTYPE_BYTES.get(_normal(model.kv_dtype))
    kv_bytes = None
    kv_baseline_bytes = None
    kv_range = None
    allocated_context = None
    allocation_policy = "analytical_baseline_only"
    if _normal(model.attention_variant) == "full" and dtype_bytes is not None:
        if all(value is not None for value in (model.layers, model.kv_heads, model.head_dim)):
            kv_baseline_bytes = (
                2
                * model.layers
                * workload.context_tokens
                * model.kv_heads
                * model.head_dim
                * dtype_bytes
                * workload.concurrent_requests
            )
            allocated_context = workload.context_tokens
            if _normal(config.runtime.backend) == "llama.cpp" and config.runtime.version in (
                RUNTIME_VERSION,
                RUNTIME_COMMIT,
            ):
                allocated_context = ((workload.context_tokens + 255) // 256) * 256
                allocation_policy = "llama_cpp_v0_8_0_256_token_layout_range"
            kv_bytes = (
                2
                * model.layers
                * allocated_context
                * model.kv_heads
                * model.head_dim
                * dtype_bytes
                * workload.concurrent_requests
            )
            kv_lower = kv_bytes
            if allocation_policy != "analytical_baseline_only":
                combined_tokens = workload.context_tokens * workload.concurrent_requests
                padded_combined = ((combined_tokens + 255) // 256) * 256
                kv_lower = (
                    2
                    * model.layers
                    * padded_combined
                    * model.kv_heads
                    * model.head_dim
                    * dtype_bytes
                )
            kv_range = ByteRange(lower=kv_lower, upper=kv_bytes)
    else:
        warnings.append("KV cache is unknown: this attention variant or KV dtype is not modeled.")

    if placement.weights == "cpu":
        cpu_weights, gpu_weights = model.artifact_bytes, 0
    elif placement.weights == "gpu":
        cpu_weights, gpu_weights = 0, model.artifact_bytes
    else:
        gpu_weights = placement.gpu_weight_bytes
        cpu_weights = None if model.artifact_bytes is None else model.artifact_bytes - gpu_weights
        warnings.append(
            "The requested weight-byte split is hypothetical. Actual tensor/layer granularity "
            "may prevent this allocation; no layer count is predicted."
        )
    gpu_capacity = (
        hw.gpu.usable_vram_bytes if hw.gpu and hw.gpu.memory_kind == "dedicated" else None
    )
    gpu = _budget(
        gpu_capacity,
        {
            "weights": _exact(gpu_weights),
            "kv_cache": kv_range if placement.kv_cache == "gpu" else _exact(0),
            "compute_buffers": memory.gpu_compute if gpu_used else _exact(0),
            "runtime_reservation": memory.gpu_runtime if gpu_used else _exact(0),
            "headroom": memory.gpu_headroom if gpu_used else _exact(0),
        },
        used=gpu_used,
    )
    ram = _budget(
        hw.ram_bytes,
        {
            "weights": _exact(cpu_weights),
            "kv_cache": kv_range if placement.kv_cache == "cpu" else _exact(0),
            "process_buffers": memory.ram_process,
            "runtime_reservation": memory.ram_runtime,
            "headroom": memory.ram_headroom,
        },
    )
    compatibility = _compatibility(request)
    fits = (gpu.fit, ram.fit)
    theoretical_fit: Fit = (
        "exceeds"
        if "exceeds" in fits
        else "unknown"
        if "unknown" in fits
        else "borderline"
        if "borderline" in fits
        else "fits"
    )
    if missing or compatibility.status != "documented":
        fit_state = "unknown_unsupported"
    elif theoretical_fit == "exceeds":
        fit_state = "unlikely"
    elif theoretical_fit != "fits":
        fit_state = "unknown_unsupported"
    elif placement.weights == "gpu" and placement.kv_cache == "cpu":
        fit_state = "supported_with_offload"
    else:
        fit_state = "supported"
    if any(
        p.origin == "synthetic"
        for p in (
            hw.provenance,
            model.provenance,
            config.runtime.provenance,
        )
    ):
        warnings.append(
            "Synthetic profile: these values do not describe a verified computer or model."
        )
    if missing:
        warnings.append("Missing metadata or assumptions prevent a complete fit assessment.")
    return Estimate(
        estimator_version=ESTIMATOR_VERSION,
        inputs=request,
        gpu=gpu,
        ram=ram,
        kv_cache_bytes=kv_bytes,
        kv_cache_baseline_bytes=kv_baseline_bytes,
        kv_cache_allocation_bytes=kv_range,
        allocated_context_tokens_per_request=allocated_context,
        kv_allocation_policy=allocation_policy,
        theoretical_fit=theoretical_fit,
        fit_state=fit_state,
        compatibility=compatibility,
        evidence=Evidence(),
        missing_fields=sorted(missing),
        warnings=warnings,
        assumptions=[
            "Fit states are conditional on declared inputs and ranges, "
            "not verified execution support.",
            "Artifact bytes represent stored weights; "
            "active MoE parameters never reduce stored bytes.",
            "KV uses full context per request times concurrent slots, "
            "without prefix sharing or reuse.",
            "For pinned llama.cpp, KV lower bounds round combined context to 256 tokens; "
            "upper bounds round each slot separately. The range covers unspecified unified "
            "versus per-slot layouts; kv_cache_bytes is its upper bound. Other allocator "
            "overhead must be included in explicit buffer/reservation ranges.",
            "Batch/microbatch affect runtime buffers; "
            "supplied buffer ranges must cover those settings.",
            "Ranges are user-supplied assumptions, "
            "not calibrated statistical prediction intervals.",
            "Usable VRAM excludes other applications; explicit headroom is an additional reserve.",
            "RAM process buffers must cover host copies, staging, repacking, and loading peaks; "
            "these are not inferred from artifact size.",
            "CUDA rules assume a compatible driver/toolkit and a build targeting the stated GPU; "
            "CPU rules assume a compatible build. Neither is probed.",
        ],
    )
