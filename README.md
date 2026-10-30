# Local AI Hardware Lab

**Predict Before You Buy**

An open-source project to estimate whether a local language model can run on specific hardware before purchasing the computer or downloading the model.

## Status
Planning / bootstrap — v0.1.0. No performance claims or verified benchmarks yet.

## Goals
- Hardware and model profiles with explicit provenance.
- Explainable estimates of weights, KV cache, runtime overhead, GPU/RAM fit.
- Uncertainty and evidence labels: Measured, Calibrated, Experimental.
- Opt-in local benchmarking with review before sharing.
- Reproducible validation on held-out hardware configurations.

## MVP scope
1. Hardware input: GPU VRAM, system RAM, CPU, OS, backend, power limits where known.
2. Model input: architecture, parameter count, tensor quantization, context, backend.
3. Conservative memory budgeting and fit classification, including uncertainty.
4. Comparison reports with visible assumptions and missing data.
5. Automated tests of estimators and edge cases.

**Out of scope for MVP:** claiming precise tokens/sec without calibration; automatic upload of user data; SSD offloading performance predictions.

## Planned stack
- Web: Next.js + TypeScript
- API: Python + FastAPI
- Persistence: PostgreSQL
- Estimation: Python, testable analytical models
- Benchmark runner (later): llama.cpp with user permission

## Principles
1. Never present theoretical bounds as empirical benchmark results.
2. Make assumptions, backend versions, and device limits visible.
3. Separate model weights, KV-cache, compute buffers and runtime overhead.
4. Do not upload prompts, files, hardware identifiers or benchmark results without explicit opt-in.
5. Evaluate error and interval coverage on held-out device families.
6. No external GPU is needed to develop the first analytical prototype.

See [the MVP specification](docs/MVP_SPEC.md) and [architecture](docs/ARCHITECTURE.md).

## License
License selection planned: Apache-2.0. Do not treat this README as a license grant until a LICENSE file is added.
