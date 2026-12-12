<p align="center">
  <img src="docs/brand/RunAtlas%20AI_%20Know%20Your%20Machine.png" alt="RunAtlas AI — Know Your Machine. Know Your AI." width="100%">
</p>

<h1 align="center">RunAtlas AI</h1>

<p align="center"><strong>Know Your Machine. Know Your AI.</strong></p>
<p align="center">Predict before you buy. Understand before you run.</p>

<p align="center">
  <a href="https://runatlas-ai.smartcody94.workers.dev/">Try Web preview</a> ·
  <a href="#run-locally">Get started</a> ·
  <a href="#what-you-can-do-today">Features</a> ·
  <a href="docs/AI_HARDWARE_LITERACY.md">Manifesto</a> ·
  <a href="docs/LOCAL_BETA.md">Documentation</a> ·
  <a href="LICENSE">Apache-2.0</a>
</p>

RunAtlas AI is an open-source initiative for **AI Hardware Literacy**. It helps you understand the relationship between local AI workloads, hardware capacity, runtime compatibility and resource requirements — before you invest in a new machine or attempt to run a model.

## What you can do today

| Capability | Current status |
| --- | --- |
| Estimate RAM and VRAM requirements | Experimental analytical memory budgets with explicit assumptions |
| Compare computers | Compare the same declared model and workload on 2–10 configurations |
| Understand compatibility | Documented, unknown or unsupported; independent of theoretical memory fit |
| Inspect model memory | Weight placement, context, KV cache, concurrency and overhead ranges |
| Reproduce estimates | Standalone Python engine, typed local API and saved input snapshots |
| Collect local benchmark observations | CPU adapter implemented; real-device qualification pending; uploads disabled |

**Evidence matters:** no verified benchmarks, calibrated predictions, or accuracy claims are available. Starter examples are synthetic. The first product release is not yet published. The full application is local-only; a limited public Web preview is hosted separately.

**Developer-platform candidate:** see the [local beta guide](docs/LOCAL_BETA.md), [acceptance checklist](docs/RELEASE_READINESS.md), [decision tools](docs/DECISION_TOOLS.md), and [integrations](docs/DEVELOPER_INTEGRATIONS.md). The proposed local beta adds guided decisions, a workload passport, capacity alternatives, model metadata inspection, an academy, a capability map, and developer CLI/API tools. This branch is a candidate, not a published release. MCP is a preview; benchmark qualification and public data remain separate gates.

## Web preview and local edition

The independent [Cloudflare Web preview](docs/CLOUDFLARE_WEB.md) is designed for static hosting: browser-side memory budgeting, two-computer comparison, cost and learning. It is not the full local application, and Cloudflare confirms deployment at [runatlas-ai.smartcody94.workers.dev](https://runatlas-ai.smartcody94.workers.dev/). Independent HTTP verification remains pending. The local edition keeps detailed compatibility and developer tools on your own machine. The optional [desktop companion](docs/DESKTOP_COMPANION.md) provides consented local discovery and manual JSON transfer to the Web preview.

## Quick start — local beta candidate

Follow the [local beta guide](docs/LOCAL_BETA.md) to prepare a clean local installation. No GPU or model weights are required. Use the reviewed commit (or release tag once published); never expose the unauthenticated local service to the public Internet.

- [Proposed beta release notes](docs/releases/v0.1.0-beta.1.md)
- [Contributing](CONTRIBUTING.md) and [community evidence roadmap](docs/IMPACT_AND_EVIDENCE.md)
- [Security and vulnerability reporting](SECURITY.md)

## A new literacy for the AI age

For years, digital literacy meant knowing how to use a computer. AI literacy is often framed as knowing how to use a model. We believe a third layer is becoming essential: knowing the computing resources that make AI possible.

AI is not detached from the physical world. Every generated token, every context window, and every inference has a material cost in memory, computation, time, and energy. A machine is not defined by its price or its GPU name alone; its practical AI capability depends on the relationship between its resources, the workload, the model artifact, and the runtime.

**AI maturity starts with hardware awareness.** The question is not simply "What can AI do?" but also "What can my machine do, under which assumptions, and at what cost?" Understanding those limits helps people make informed purchases, use existing hardware more effectively, plan upgrades, and decide when local, cloud, or hybrid computing makes sense.

We call this idea **AI Hardware Literacy**. It should be accessible to students, developers, researchers, hobbyists, and organizations, not only infrastructure specialists. It is not a demand that everyone own expensive hardware: an informed person can recognize when a modest device is sufficient, when a workload must change, and when more compute is genuinely needed.

### Our principles

- **Know before you buy.** Start with the workload and the evidence, not a marketing label.
- **Understand before you run.** Memory fit is not the same as compatibility, speed, or quality.
- **Use what you have wisely.** Bigger is not automatically better; efficiency, privacy, access, and cost matter.
- **Measure before you claim.** Separate theoretical estimates, actual observations, and validated predictions. Unknowns are meaningful results.
- **Keep knowledge open.** Make methods inspectable, assumptions visible, and participation accessible, with privacy and consent built in.

Our long-term vision is an atlas of practical AI capability: tools to understand hardware, compare models and configurations, evaluate operating costs, and learn from reproducible measurements. This is a direction, not a claim that those capabilities are already complete.

Read the [manifesto](docs/AI_HARDWARE_LITERACY.md) and [brand direction](docs/brand/README.md).

## Current implementation and evidence

MVP v0.1 (estimator v0.1.1) includes a Next.js/TypeScript UI, typed FastAPI endpoints, a standalone deterministic Python estimator, and PostgreSQL input/prediction snapshots. No GPU, inference runtime, or model download is needed to develop it.

**There are no verified benchmarks, calibration results, performance predictions, or accuracy claims.** Every estimate is `experimental`. All included example computers, model artifacts, and overhead ranges are explicitly **synthetic**. They are not recommendations or measured overhead defaults.

The first **product release v0.1.0 is being prepared, not published**. It includes corrected estimator/API v0.1.1; internal estimator versions remain separate from the product release label. See the [changelog](CHANGELOG.md), [installation and limitations guide](docs/INSTALLATION.md), [draft release notes](docs/releases/v0.1.0.md), and [verification record](docs/RELEASE_VERIFICATION_v0.1.0.md).

Community Benchmark Agent v0.2 now includes the **M2 local CPU llama.cpp adapter** (development version 0.2.0a2), built on M1's one-use consent, private plans, closed reports, preview, and atomic export. It implements native throughput counters, token-event TTFT, sampled root RSS, startup-to-ready, and a hard-deadline process guardian for explicitly supplied local files. **Implementation and automated tests are available; real llama.cpp/model/device qualification is pending.** Native model-load timing is unavailable, effective settings are partial, and uploads remain disabled. The default offline/M1 adapter still returns `not_run`; execution requires `--adapter llama-cpp` and explicit terminal approval. See the [quick start](agents/benchmark/README.md), [M2 prerequisites and qualification steps](docs/BENCHMARK_AGENT_M2.md), and [roadmap](docs/BENCHMARK_AGENT_V0.2_ROADMAP.md). This unreleased work is separate from product v0.1.0.

## Run locally

For maintainers without local Linux hardware, an [opt-in GitHub Actions qualification path](docs/M2_ACTIONS_QUALIFICATION.md) is prepared. It is disabled by default, requires two explicit maintainer actions, pins the official model/source and bounds resources. Observations are discarded by default; [M2.1 private evidence](docs/M2_1_PRIVATE_EVIDENCE.md) adds a separately approved, one-day sanitized artifact in a private repository. Agent uploads and community submission remain disabled. No real qualification run has been dispatched.

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js 24, npm, and Docker Compose (or PostgreSQL 17). Dependencies are locked in `uv.lock` and `package-lock.json`.

```bash
uv sync --frozen
npm ci
docker compose up -d --wait
cp .env.example .env
```

The example database credentials are for the local development container only. Its port is bound to loopback. To load configuration into each terminal that runs the services:

```bash
set -a
. ./.env
set +a
```

Apply migrations, then run the API:

```bash
uv run alembic -c services/api/alembic.ini upgrade head
uv run uvicorn lahl_api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal, load the same environment and start the frontend:

```bash
npm run dev
```

Open **http://127.0.0.1:3000**. The UI forwards `/api/v1/*` to `API_ORIGIN` (default `http://127.0.0.1:8000`). API documentation is at **http://127.0.0.1:8000/docs**. `npm run build` and `npm start` run the production frontend; keep the API running separately. Database migrations are explicit, including on an existing installation. `docker compose stop` preserves local records in its named volume.

The application is intended for local, single-user use. It has no authentication, account management, public deployment configuration, or prediction-history UI. Pointing `DATABASE_URL` at another database explicitly changes where records are stored.

## What the estimate means

- All calculations use integer **bytes**. UI capacities and ranges use **GiB = 2³⁰ bytes**, rounded for display; the API and expandable result JSON retain exact byte counts; small nonzero values display in bytes.
- Stored weight memory uses **supplied artifact bytes**, not parameter count multiplied by quantization bits. Active MoE parameters do not reduce stored weights. Artifact size is an analytical proxy for resident weights, not a claim about backend tensor allocation or repacking.
- Full-attention KV baseline: `2 × layers × context_tokens × kv_heads × head_dim × dtype_bytes × concurrent_requests`. MHA, GQA, and MQA use their declared KV-head counts. Only equal K/V dimensions and unquantized `f16`, `bf16`, and `f32` KV are modeled. The response separates `kv_cache_baseline_bytes` from `kv_cache_allocation_bytes`. For the pinned llama.cpp version, the allocation range rounds combined context **up to a multiple of 256** for its lower bound and each slot separately for its upper bound. This covers unspecified unified/per-slot layouts; a capacity inside the range is borderline, not a definite failure. `kv_cache_bytes` retains the upper bound, while `allocated_context_tokens_per_request` records the per-slot upper context and `kv_allocation_policy` records the policy. Other runtime versions receive a flagged analytical baseline only.
- Context is the allocated maximum **per request**. Input plus output token counts must fit it. Concurrent slots multiply reserved KV capacity; batch and microbatch describe processing chunks and do not multiply KV. No scheduler, shared-prefix, latency, or concurrency performance is predicted. The pinned llama.cpp rule flags more than 256 slots as unsupported, independently of memory fit.
- GPU allocation sums GPU weights, GPU KV, compute buffers, and runtime reservation. RAM allocation sums CPU weights, CPU KV, process buffers, and runtime reservation. Explicit headroom is then added to each required budget. RAM process ranges must cover host copies, staging, repacking, and loading peaks. Usable VRAM should already exclude other applications.
- CPU, GPU, and user-specified split weight placement are available; KV placement is separate. Byte splits are **hypothetical** and may not map to actual tensors/layers. No layer counts or offloading speeds are inferred. Every arbitrary split remains operationally **unknown**, even if its theoretical budget fits. Split/CPU weights with a whole GPU KV cache also have unknown operational compatibility. Full GPU weights with CPU KV can receive conditional `supported_with_offload`; CPU-only allocations do not imply GPU acceleration.
- Supply both bounds of applicable buffer, reservation, and headroom ranges. GPU ranges are irrelevant for CPU-only allocation. Missing bounds/metadata remain unknown; no hidden overhead defaults fill them. The synthetic examples are the only prefilled assumptions.
- Ranges describe assumptions, **not confidence intervals or validated bounds**. Changing batch/context/runtime settings requires reviewing buffer assumptions. Overhead scaling is not inferred.

The result separates theoretical memory fit (`fits`, `exceeds`, `borderline`, `unknown`) from runtime compatibility (`documented`, `unsupported`, `unknown`). Both memory budgets' upper bounds must fit for conditional support. A lower bound over capacity is a definite budget failure; a range crossing capacity is borderline. Missing essential metadata or unmodeled compatibility produces `unknown_unsupported`, even when the known arithmetic fits.

Fit states are `supported`, `supported_with_offload`, `unlikely`, and `unknown_unsupported`. **“Supported” means conditional on the supplied metadata, allocation, and overhead assumptions. It does not establish verified execution support.** User metadata and exact artifacts are not probed or downloaded.

The initial documented compatibility rule is deliberately narrow: llama.cpp **v0.8.0** (or commit `8642541b255bfb5dc39cd351a178be09013a55d6`), Linux x86_64, Llama GGUF, `q4_0`/`q8_0`/`f16`/`bf16`/`f32` weights, and CPU or dedicated NVIDIA Ampere/Ada CUDA devices. A compatible CPU build, CUDA driver/toolkit, and correctly targeted binary are assumptions. Rules cite pinned upstream [build](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/docs/build.md) and [runtime](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/README.md) documentation; none of these configurations has been benchmarked here. Other metadata can still produce analytical components, with compatibility flagged as unknown or unsupported.

## API and storage

- `GET /api/v1/health`: database/schema readiness, estimator version, and telemetry status; unavailable database or missing schema returns 503.
- `POST /api/v1/simulate`: `{configuration, model, workload}`. Configuration contains hardware, runtime/version, placement, and explicit memory ranges.
- `POST /api/v1/compare`: `{model, workload, configurations}` with 2–10 candidates. Model and workload exist once in the request and cannot be overridden per computer.

See `/docs` for full schemas. Invalid values return 422. Incomplete scientific metadata returns a saved 200 response with explicit unknowns. Responses include input snapshots, component ranges, provenance, evidence, assumptions, limitations, estimator version, and prediction IDs. Comparison also returns a comparison ID. A storage failure returns 503 and rolls back the entire transaction; results are never silently discarded or partially saved.

Readiness and writes require migration `0002_snapshot_guards`; run `alembic upgrade head` on an existing v0.1 installation. Historical snapshots are retained unchanged, including their original estimator version. Estimator v0.1.0 is reproducible from commit `d0ecc115d6d8deb23ce71b9577e94c72274fcb5b`; v0.1.1 records the corrected allocation policy.

Each successful request stores immutable snapshots in `hardware_profiles`, `model_artifacts`, `runtime_profiles`, `workload_profiles`, and `predictions`. Comparisons share model/workload snapshots. UUID references, schema versions, creation times, estimator versions, and indexed foreign keys preserve reproducibility. PostgreSQL triggers reject UPDATE, DELETE, and TRUNCATE on all five snapshot tables. Privileged administrators can still change the schema; this is not a cryptographic audit log. There are no update/delete endpoints or seeded prediction/benchmark records.

Produce an example API request without inventing real model metadata:

```bash
uv run python -c 'import json; from lahl_catalog import load_examples; print(json.dumps(load_examples()[0]["request"]))' > /tmp/lahl-example.json
curl --fail-with-body http://127.0.0.1:8000/api/v1/simulate \
  -H 'Content-Type: application/json' --data-binary @/tmp/lahl-example.json
```

## Tests and CI

Create an isolated test database once, then set its URL (the name must end in `_test`; tests use separate temporary schemas):

```bash
docker compose exec -T postgres createdb -U lab lab_test
export TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lab_test
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
npm run api:types:check
npm run typecheck
npm test
npm run build
npx playwright install --with-deps chromium
npm run test:e2e
```

Without `TEST_DATABASE_URL`, PostgreSQL integration tests are explicitly skipped; pure estimator and request-validation tests still run. CI supplies PostgreSQL and runs the full suite. Browser tests start fresh API/frontend services and save synthetic requests into `DATABASE_URL`; run migrations first and leave ports 3000/8000 free. CI runs the browser flow against the production build; local tests use the development server. Use `CI=1 npm run test:e2e` after `npm run build` to reproduce the production test. They exercise real HTTP simulation/comparison, missing metadata, and a mobile viewport.

Tests cover deterministic arithmetic, known MHA/GQA/MQA KV sizes, exact Q4/Q8 artifact sizes, context/concurrency scaling, offload placement, independent RAM/VRAM failures, headroom boundaries, incomplete metadata, unsupported configurations, API validation, migrations, transactional rollback, UI uncertainty/error handling, and shared comparison workloads. These tests verify software behavior and formulas; they do **not** establish empirical accuracy.

After changing API schemas or synthetic examples:

```bash
npm run api:types
uv run python scripts/export_test_fixtures.py
```

Generated TypeScript types and synthetic analytical UI fixtures are checked for drift in CI. Python estimation lives in `packages/simulation`, example metadata in `packages/catalog`, the API in `services/api`, and the UI in `apps/web`.

## Privacy and missing capabilities

The local API accepts only `localhost`/`127.0.0.1` Host values, rejects untrusted browser origins, and requires `application/json` for writes. `LAHL_UI_ORIGINS` can explicitly allow another local UI port (no wildcards or remote origins). Bodies are limited to 256 KiB and 64 nesting levels; non-finite JSON numbers and NUL text are rejected. Memory inputs and derived KV allocations are bounded to 1 PiB per component so totals remain exact JavaScript integers. Browser requests time out after 15 seconds; an unconfirmed response has **unknown save status**, so automatic retries are disabled. These boundaries do not add authentication or make the service suitable for public hosting.

Application telemetry is absent; health reports it off. Next.js telemetry is disabled in npm scripts and CI. The main browser application has no analytics SDKs, external fonts, automatic hardware probing, uploads, automatic remote model lookups, prompt fields, serial numbers, or personal file-path fields. The optional CLI adds explicitly invoked local discovery and public metadata-only retrieval; these are not enabled automatically. Its requests contain counts and declared metadata only; do not put sensitive information into descriptive labels. API request-body logging is absent, and database failures return generic errors without SQL or connection credentials. The separate M2 agent uses private local paths and process sampling only during explicitly approved runs; its sanitized local reports exclude prompts, completions, paths, identifiers, and session keys.

The estimator only emits experimental evidence and produces no numerical tokens/sec, latency, speed bounds, or accuracy percentages. The separate M2 agent may record actual instrumented observations as measured/unverified; fixture reports remain test-only and cannot be exported. Calibrated evidence and accuracy claims remain unavailable. Future empirical validation needs reproducible real measurements, independent device-family holdouts, error analysis, and interval-coverage evaluation before stronger claims.

Still missing: Metal/unified/shared-memory modeling, other runtime/version/device support, multi-GPU/eGPU, SSD offload, broad automatic metadata extraction and device discovery, additional tensor/buffer allocation alignment (beyond the pinned 256-token KV context padding), quantized KV blocks, sliding-window/MLA/recurrent attention, mixed KV dimensions, tensor-level offload mapping, loading-peak inference, model context-limit/quality validation, scheduling/agent concurrency prediction, empirical benchmark qualification/ingestion, calibration, and validation-split storage.

The [technical and scientific review of PR #2](docs/PR_2_REVIEW.md) records findings, reproducible regressions, fixes, and remaining limits.

The original [MVP specification](docs/MVP_SPEC.md), [architecture](docs/ARCHITECTURE.md), and [task 001](docs/CODEX_TASK_001.md) remain the product baseline.

## Product vision

Our longer-term goal is an open atlas of practical AI capability, bringing model planning, hardware awareness, resource estimates, cost and reproducible measurements together.

<details>
<summary>Explore the future interface concept</summary>

**Illustration only — not an application screenshot.** All fit scores, throughput, latency, and energy figures shown are fictional design examples, not measured results or validated predictions. Some features are not implemented.

![RunAtlas AI future interface concept](docs/brand/runatlas_ai_hardware_intelligence_platform.png)

</details>

<details>
<summary>AI Hardware Literacy manifesto poster</summary>

<p align="center">
  <img src="docs/brand/runatlas_ai_know_your_machine.png" alt="AI Hardware Literacy manifesto poster" width="480">
</p>

</details>

[Visual identity and artwork gallery](docs/brand/README.md).


## License

Licensed under the [Apache License 2.0](LICENSE), adopted on `main` in commit `7b3e81a`. Third-party dependencies, model artifacts, and runtime binaries retain their own licenses; this repository does not grant rights to redistribute them.
