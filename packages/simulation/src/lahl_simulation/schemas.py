from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

MAX_INPUT_BYTES = 2**50
ByteCount = Annotated[int, Field(strict=True, ge=0, le=MAX_INPUT_BYTES)]
PositiveCount = Annotated[int, Field(strict=True, gt=0, le=1_000_000)]


def storable_text(value: str) -> str:
    if "\x00" in value:
        raise ValueError("text must not contain NUL characters")
    return value


Text = Annotated[str, Field(min_length=1, max_length=200), AfterValidator(storable_text)]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Provenance(Schema):
    origin: Literal["user_supplied", "synthetic"] = "user_supplied"
    description: Text = "User-declared metadata; not independently verified."


class ByteRange(Schema):
    lower: Annotated[int, Field(strict=True, ge=0)]
    upper: Annotated[int, Field(strict=True, ge=0)]

    @model_validator(mode="after")
    def ordered(self):
        if self.lower > self.upper:
            raise ValueError("lower must not exceed upper")
        return self


class RemainingRange(Schema):
    lower: int
    upper: int


class AssumptionRange(ByteRange):
    # Bound inputs independently of summed output ranges. Five components of at most
    # 1 PiB remain exact JavaScript integers, including signed remaining capacity.
    lower: ByteCount
    upper: ByteCount


class GPU(Schema):
    vendor: Text | None = None
    architecture: Text | None = None
    memory_kind: Literal["dedicated", "shared", "unknown"] = "unknown"
    usable_vram_bytes: ByteCount | None = None


class Hardware(Schema):
    label: Text
    os: Text | None = None
    cpu: Text | None = None
    cpu_architecture: Text | None = None
    ram_bytes: ByteCount | None = None
    power_limit_watts: Annotated[float, Field(gt=0, le=10000, allow_inf_nan=False)] | None = None
    gpu: GPU | None = None
    provenance: Provenance = Field(default_factory=Provenance)


class Runtime(Schema):
    backend: Text | None = None
    version: Text | None = None
    device: Literal["cpu", "cuda"]
    provenance: Provenance = Field(default_factory=Provenance)


class ModelArtifact(Schema):
    label: Text
    revision: Text | None = None
    architecture: Text | None = None
    format: Text | None = None
    quantization: Text | None = None
    artifact_bytes: ByteCount | None = None
    layers: PositiveCount | None = None
    attention_heads: PositiveCount | None = None
    kv_heads: PositiveCount | None = None
    head_dim: PositiveCount | None = None
    attention_variant: Text | None = None
    kv_dtype: Text | None = None
    parameter_count: Annotated[int, Field(strict=True, gt=0, le=10**15)] | None = None
    active_parameters: Annotated[int, Field(strict=True, gt=0, le=10**15)] | None = None
    provenance: Provenance = Field(default_factory=Provenance)

    @model_validator(mode="after")
    def validate_heads(self):
        if self.attention_heads is not None and self.kv_heads is not None:
            if self.kv_heads > self.attention_heads or self.attention_heads % self.kv_heads:
                raise ValueError("attention_heads must be a multiple of kv_heads")
        if self.artifact_bytes == 0:
            raise ValueError("artifact_bytes must be positive when supplied")
        if (
            self.parameter_count is not None
            and self.active_parameters is not None
            and self.active_parameters > self.parameter_count
        ):
            raise ValueError("active_parameters must not exceed parameter_count")
        return self


class Workload(Schema):
    context_tokens: PositiveCount
    batch_tokens: PositiveCount
    microbatch_tokens: PositiveCount
    input_tokens: Annotated[int, Field(strict=True, ge=0, le=1_000_000)]
    output_tokens: Annotated[int, Field(strict=True, ge=0, le=1_000_000)]
    concurrent_requests: Annotated[int, Field(strict=True, gt=0, le=1024)]

    @model_validator(mode="after")
    def valid_workload(self):
        if self.microbatch_tokens > self.batch_tokens:
            raise ValueError("microbatch_tokens must not exceed batch_tokens")
        if self.input_tokens + self.output_tokens > self.context_tokens:
            raise ValueError(
                "input_tokens + output_tokens must not exceed per-request context_tokens"
            )
        return self


class Placement(Schema):
    weights: Literal["cpu", "gpu", "split"]
    gpu_weight_bytes: ByteCount | None = None
    kv_cache: Literal["cpu", "gpu"]

    @model_validator(mode="after")
    def validate_split(self):
        if self.weights == "split" and self.gpu_weight_bytes is None:
            raise ValueError("split placement requires gpu_weight_bytes")
        if self.weights != "split" and self.gpu_weight_bytes is not None:
            raise ValueError("gpu_weight_bytes is only used with split placement")
        return self


class MemoryAssumptions(Schema):
    gpu_compute: AssumptionRange | None = None
    gpu_runtime: AssumptionRange | None = None
    gpu_headroom: AssumptionRange | None = None
    ram_process: AssumptionRange | None = None
    ram_runtime: AssumptionRange | None = None
    ram_headroom: AssumptionRange | None = None


class Configuration(Schema):
    hardware: Hardware
    runtime: Runtime
    placement: Placement
    memory: MemoryAssumptions = Field(default_factory=MemoryAssumptions)


class SimulationRequest(Schema):
    configuration: Configuration
    model: ModelArtifact
    workload: Workload

    @model_validator(mode="after")
    def validate_weight_bytes(self):
        placement = self.configuration.placement
        if placement.weights == "split" and self.model.artifact_bytes is not None:
            if not 0 < placement.gpu_weight_bytes < self.model.artifact_bytes:
                raise ValueError("split gpu_weight_bytes must be between zero and artifact_bytes")
        model = self.model
        if all(value is not None for value in (model.layers, model.kv_heads, model.head_dim)):
            context = ((self.workload.context_tokens + 255) // 256) * 256
            # Largest supported unquantized dtype is f32 (4 bytes); use the supplied
            # dtype when known. This also bounds incomplete/unsupported requests safely.
            scalar_bytes = {"f16": 2, "bf16": 2, "f32": 4}.get((model.kv_dtype or "").lower(), 4)
            kv_bytes = (
                2
                * model.layers
                * context
                * model.kv_heads
                * model.head_dim
                * scalar_bytes
                * self.workload.concurrent_requests
            )
            if kv_bytes > MAX_INPUT_BYTES:
                raise ValueError("derived KV memory exceeds the supported 1 PiB byte limit")
        return self


class CompareRequest(Schema):
    model: ModelArtifact
    workload: Workload
    configurations: Annotated[list[Configuration], Field(min_length=2, max_length=10)]

    @model_validator(mode="after")
    def validate_configurations(self):
        for configuration in self.configurations:
            SimulationRequest(configuration=configuration, model=self.model, workload=self.workload)
        return self


Fit = Literal["fits", "exceeds", "borderline", "unknown"]


class MemoryBudget(Schema):
    used: bool
    capacity_bytes: ByteCount | None
    components: dict[str, ByteRange | None]
    allocation_bytes: ByteRange | None
    required_bytes: ByteRange | None
    remaining_bytes: RemainingRange | None
    fit: Fit


class Compatibility(Schema):
    status: Literal["documented", "unsupported", "unknown"]
    reasons: list[str]
    sources: list[str]


class Evidence(Schema):
    level: Literal["measured", "calibrated", "experimental"] = "experimental"
    description: str = "Analytical estimate with unvalidated assumptions; no empirical validation."


class Estimate(Schema):
    estimator_version: str
    units: Literal["bytes"] = "bytes"
    inputs: SimulationRequest
    gpu: MemoryBudget
    ram: MemoryBudget
    kv_cache_bytes: int | None
    kv_cache_baseline_bytes: int | None
    kv_cache_allocation_bytes: ByteRange | None
    allocated_context_tokens_per_request: int | None
    kv_allocation_policy: str
    theoretical_fit: Fit
    fit_state: Literal["supported", "supported_with_offload", "unlikely", "unknown_unsupported"]
    compatibility: Compatibility
    evidence: Evidence
    assumptions: list[str]
    warnings: list[str]
    missing_fields: list[str]
