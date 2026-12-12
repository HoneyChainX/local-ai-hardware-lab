# Changelog

Product releases and internal estimator versions are tracked separately. Entries describe implemented behavior unless explicitly marked as design work. No Git tag or GitHub release is created by this file.

## Unreleased

- Updated the locked Next.js dependency from 16.4.3 to 16.5.1 and related registry packages using the reviewed npm-generated lockfile remediation. The npm production audit now rejects moderate and higher advisories; rerun full CI on the changed lockfile before publication.

- RunAtlas AI developer-platform candidate: AI Hardware Literacy guide and academy, guided decisions, workload-specific hardware passport and reduced local export, capacity-only alternatives, capability map, offline model metadata review, opt-in discovery/metadata CLI, stateless SDK/API, energy and ownership-cost arithmetic, local runtime probes, and optional MCP preview. See [local beta scope](docs/LOCAL_BETA.md) and [release gates](docs/RELEASE_READINESS.md). No validated speed predictions or public benchmark data.

- M2.1 qualification evidence: separate closed summary schema, actual per-trial measurements/methods/uncertainty and minimized environment metadata, explicit two-dispatch private-retention consent, live private-visibility checks, bounded secure handoff and optional one-day private artifact. Default discard, disabled qualification, one-use approval, billing acknowledgment and disabled agent uploads remain. No real observation, community ingestion, calibration or publication is introduced. See [consent, retention and limitations](docs/M2_1_PRIVATE_EVIDENCE.md).

- Prepared manual-only M2 GitHub Actions qualification on Ubuntu 24.04, with a separate expiring one-use maintainer authorization workflow, immutable official Qwen model/license/hash pins, source-built llama-server, bounded filesystem/cgroup/network controls, and offline/synthetic security tests. Both real workflows remain disabled by default and unexecuted; observations/logs are not published, agent uploads remain disabled, and no calibration or visibility change occurs. M2.1 adds optional private retention; original discard behavior remains the default. See [authorization, billing, limits and first-run steps](docs/M2_ACTIONS_QUALIFICATION.md).

- Benchmark Agent **M2 implementation, 0.2.0a2**: opt-in pinned Linux CPU llama.cpp adapter for user-provided files; independent process guardian, native throughput/SSE token-event TTFT, sampled root RSS, startup-to-ready, observed settings/counters, and descriptive per-trial summaries. Controlled subprocess/security integration tests and exact real-run prerequisites are documented. **Real-runtime/device qualification remains pending**; no runtime/model was downloaded, no real benchmark dataset created, and uploads remain disabled. Native model-load timing is unavailable and effective settings remain partial. See [M2 guide](docs/BENCHMARK_AGENT_M2.md) and [verification](docs/BENCHMARK_AGENT_M2_VERIFICATION.md).
- M1 offline core (introduced in 0.2.0a1): private plans, one-use explicit run consent, cooperative extension interfaces, closed local reports, exact-byte preview, and restrictive atomic export. The default offline adapter still returns `not_run`; M2 requires explicit adapter selection and new consent. Existing MVP behavior and historical M1 schema remain preserved.
- Offline consent/privacy/property/schema/CLI/file-safety tests, standalone wheel-install CI, and generated local report schema with drift checks. Existing MVP evidence and persistence remain unchanged.
- Apache License 2.0 adopted on main (`7b3e81a`); release/installation documentation now links the actual grant. Third-party model/runtime licensing remains separate.

## v0.1.0 — prepared, not published

First product release candidate, based on the MVP merged into `main` at `bf0b69ad9bf260406ed3dd9980f74fe9ca3b7459`.

### Added

- Next.js/TypeScript forms for hardware, exact model-artifact metadata, workload, explicit memory assumptions, and placement.
- Independent GPU/system-RAM budgets, component ranges, remaining capacity, conditional fit states, and comparison of computers against one model/workload.
- FastAPI `/api/v1/health`, `/api/v1/simulate`, and `/api/v1/compare`, with generated TypeScript API types.
- Standalone deterministic analytical estimator and explicitly synthetic examples.
- PostgreSQL input/prediction snapshots with provenance, model/runtime revisions, schema and estimator versions, atomic comparison persistence, and Alembic migrations.
- Local Host/Origin restrictions, bounded JSON requests, input validation, generic database errors, and telemetry disabled by default.
- Python/database, frontend, and production-browser tests; CI for tests, schema/fixture drift, TypeScript, formatting, and builds.

### Corrected during MVP review

- Estimator **v0.1.1** accounts for pinned llama.cpp's 256-token KV padding and the range between unified and per-slot cache layouts. The raw baseline remains visible separately.
- MHA/GQA/MQA use declared KV-head counts; supplied artifact bytes drive weight accounting, including stored MoE weights.
- Arbitrary byte splits remain operationally unknown; runtime sequence limits are checked independently of memory fit.
- Missing GPU metadata stays unknown, and inactive GPU allocation preserves declared device capacity.
- Safe numeric bounds, NUL rejection, malformed/non-finite JSON handling, full schema readiness checks, migration-version gating, and append-only database guards.
- Stable frontend drafts, relevant-computer validation, validated responses, bounded requests, honest unknown save status, precise small-byte displays, and production-mode browser CI.

The complete [PR #2 review](docs/PR_2_REVIEW.md) records the 17 findings and regression tests. These corrections are already merged; they are included in the first product release rather than implying an earlier published product release.

### Compatibility and evidence

- Product version: **v0.1.0**. Python workspace/API/catalog/simulation packages and estimator: **0.1.1**. Frontend package: **0.1.0**. Internal estimator v0.1.0 identifies the earlier implementation and must not be reused for corrected results.
- Required database head: `0002_snapshot_guards`; upgrade existing installations before serving requests.
- Initial documented compatibility rule: Linux x86_64, llama.cpp v0.8.0 or its pinned commit, Llama GGUF, selected weight/KV dtypes, CPU or dedicated NVIDIA Ampere/Ada. Other combinations remain unknown/unsupported.
- Every prediction is **experimental**. Examples and UI fixtures are **synthetic**. There are no measured benchmark records, calibrated models, numerical throughput predictions, or accuracy claims.
- No benchmark agent, automatic uploads, public-hosting/authentication support, shared-memory/multi-GPU modeling, tensor-level offload mapping, or empirical validation is shipped.

See [installation](docs/INSTALLATION.md), [draft release notes](docs/releases/v0.1.0.md), and [release verification](docs/RELEASE_VERIFICATION_v0.1.0.md). The repository now uses the [Apache License 2.0](LICENSE); this grant does not cover third-party model/runtime assets.
