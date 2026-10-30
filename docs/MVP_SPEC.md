# MVP v0.1 — Product and scientific specification

## Scope
Users can configure a hypothetical computer, model artifact, context length and runtime, then receive a conservative compatibility and memory estimate. Compare multiple computers against the exact same workload.

## Inputs
Hardware: GPU architecture/vendor, usable VRAM, RAM, CPU, power limits (if known), OS, backend/version.
Model: exact revision, architecture, quantization, artifact weight bytes, layer count, KV head count, head dimension, attention variant, KV dtype.
Workload: context tokens, batch/microbatch, input and output token counts, concurrent requests.

## Estimation
GPU memory = GPU weights + GPU KV cache + compute buffers + runtime reservation.
RAM = CPU weights/offload + CPU KV cache + process buffers + headroom.
For standard attention: KV bytes = 2 * layers * context_tokens * kv_heads * head_dim * dtype_bytes (subject to backend allocations and attention variants). Prefer actual model artifact size over simplistic params * bits approximations.

Fit states: supported; supported with offload; unlikely; unknown/unsupported. Exact layer offloading and tokens/s must not be asserted without enough backend-specific evidence.

## Evidence classes
Measured: reproducible test on the matching configuration.
Calibrated: model with evaluated held-out comparable hardware.
Experimental: analytical or insufficient evidence. Always show assumptions and uncertainty; never fabricate measured results.

## Initial API
POST /api/v1/simulate
POST /api/v1/compare
GET /api/v1/health

## Acceptance tests
Memory estimates are deterministic and unit-tested; GQA/MQA/standard attention tested; context scaling and headroom edge cases verified; unsupported backends flagged; no arbitrary precise tokens/s; comparison uses identical workloads.

## Not in MVP
High-confidence latency, multi-GPU, eGPU, SSD offload speed, agent concurrency prediction, auto-upload benchmark data.

## Release policy
No claims of accuracy percentages until independent empirical validation exists.
