# Architecture v0.1

```text
Next.js Web UI
    -> FastAPI (typed /api/v1 schemas)
        -> deterministic simulation package
        -> hardware/model metadata adapters
        -> provenance and evidence classifier
        -> PostgreSQL
Future optional benchmark agent
    -> local report review + opt-in
    -> benchmark ingestion quarantine + validation
    -> held-out evaluation + calibration models
```

## Suggested monorepo
- apps/web
- services/api
- packages/simulation
- packages/catalog
- agents/benchmark (later)
- tests
- docs

## Proposed database entities
hardware_profiles, model_artifacts, runtime_profiles, workload_profiles, predictions, benchmark_runs, validation_splits.

## Principles
- Preserve backend versions, model revisions, device power and memory headroom.
- Separate allocated GPU memory from shared/system RAM and disk staging.
- Treat MoE active parameters differently from stored weight bytes.
- Track assumptions and data provenance with every result.
- Never silently turn unknown data into a confident prediction.
- No telemetry by default; future benchmark upload requires preview and consent.
- Avoid serial numbers, personal file paths and prompt text.

## Validation strategy
Device-family holdouts, repeatable configurations, memory relative error, tokens/sec relative error where measurable, empirical prediction-interval coverage; publish limitations and failures.
