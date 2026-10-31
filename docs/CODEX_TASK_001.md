# Codex task 001: Implement the reproducible MVP foundation

Work on a new feature branch and create a pull request; do not merge automatically.

1. Create Next.js TypeScript web frontend with hardware/model/workload forms and a result panel.
2. Create Python FastAPI API with typed request/response models and /api/v1/health, /api/v1/simulate, /api/v1/compare.
3. Create a standalone testable analytical memory estimator with explicit units and ranges. The KV-cache baseline for standard transformer attention is 2 * layers * context * KV heads * head dimension * bytes per scalar; reject/flag attention variants not yet modeled.
4. Model GPU vs system RAM independently. Include backend compatibility and conservative headroom checks. Distinguish theoretical fit from operational support.
5. Do not output numerical tokens/sec without empirical benchmarks or a clearly named experimental theoretical bound.
6. Build tests for normal attention, GQA, MQA, Q4 vs Q8 artifact sizes, context doubling, offloading, insufficient memory, missing metadata.
7. Add structured example data but mark synthetic profiles and avoid fake benchmark records.
8. Set up CI for Python tests and TypeScript checks. Provide local run instructions.
9. Add privacy-first telemetry defaults (off) and evidence fields (measured/calibrated/experimental).
10. Explicitly list missing capabilities and uncertainty in README.

Deliver working code and tests, with PR summary and test output. Do not represent synthetic data as verified results.
