# Community Benchmark Agent v0.2 — implementation roadmap and acceptance criteria

Status: **M1 merged; M2 CPU adapter implementation and automated coverage delivered for review, empirical qualification pending.** See the [M2 guide](BENCHMARK_AGENT_M2.md) and [verification](BENCHMARK_AGENT_M2_VERIFICATION.md). No approved real executable/model was supplied or downloaded. A distinct local-only profile permits explicit user-provided artifacts and a newly authored Apache-2.0 workload; public model-catalog/fixture matching remains a gate before community eligibility. M2's real-run completion evidence below is still outstanding. No GPU provider, uploader, ingestion service, or benchmark dataset is delivered. The [architecture/privacy contract](BENCHMARK_AGENT_V0.2_ARCHITECTURE.md) remains normative; the [M1 guide](BENCHMARK_AGENT_M1.md) records the historical offline foundation.

## Milestones and dependencies

| Gate | Deliverable | Depends on | Completion evidence |
| --- | --- | --- | --- |
| M0: design and data contract | Reviewed privacy threat model, metric definitions, closed report schema, public fixture/catalog licensing review, platform capability matrix | Maintainer design approval | Review records; no fabricated measurement examples or automatic evidence promotion |
| M1: offline core | Standalone Python package, private run specification, controller, typed providers, sanitized local report, preview; uploader disabled | M0 | Unit/property/privacy tests and zero external-network assertions |
| M2: CPU llama.cpp vertical slice | Pinned direct-server adapter, fresh-process protocol, actual timing counters, token-event TTFT, RSS sampling, lifecycle/load observations, cancellation | M1 | A real local CPU run on a licensed, explicitly supplied artifact; complete recipe and limitations; no automatic model download or upload |
| M2.1: private qualification evidence | Separate closed summary, opt-in one-day private artifact, preserved manual approval/privacy/resource controls | M2 implementation and opt-in Actions design | Automated scientific/privacy/schema/security checks; actual acquisition/build/measurement/artifact delivery still needs a separately approved real attempt. No publication or community eligibility |
| M3: NVIDIA provider | Optional NVML process-memory adapter with explicit unavailable states and private runtime/device matching | M2 | Manual Linux CUDA qualification; Windows/TCC/WDDM capability tests; no use of sentinel/device totals as process values |
| M4: AMD and Apple providers | AMD SMI integration and Apple/Windows capability-specific fallbacks; a separately versioned in-process hook for Metal resource allocation and native model-load duration where stock runtime lacks them | M2; platform-specific SDK review | Actual per-platform trials and documented unsupported cases. Hook counters remain separate from physical/dedicated memory. No “all metrics supported” claim until each field is qualified |
| M5: consent-bound upload client | Exact-byte preview, ephemeral one-shot approval, destination/visibility binding, separate transport, explicit unknown-delivery state, manual idempotent retry | M1 and approved public report schema | Adversarial approval/network/privacy tests; transport cannot be invoked by ordinary run/report paths |
| M6: private quarantine service | Separately secured ingestion, schema/privacy/protocol validation, receipts, append-only observations/validation events, authorized status, and later separate publication approval | M5; service deployment/privacy review | Auth/rate/size/replay tests; rejected or unverified reports cannot become verified/calibrated; no identifiers in stored/published data or logs |
| M7: v0.2 qualification | Compatibility documentation, supported-platform evidence, reproducibility/privacy review, failure accounting, and release checklist | M2–M6 for advertised capabilities | Maintainer sign-off against the acceptance matrix below; unsupported metrics stay explicit |

Implement M1–M4 as local-only work first. Do not enable M5 merely because a transport class exists: it remains unavailable until M6 is deployed and reviewed. Partial milestones may be merged with documentation stating exactly what is implemented; they must not be advertised as a complete community benchmark system.

## Proposed implementation boundaries

- Future `agents/benchmark`: controller, CLI, runtime adapter, sensor providers, local report/preview, optional uploader. The measurement path is usable without PostgreSQL, a user account, or Internet access.
- Future `packages/benchmark_schema`: closed input/observation/public-report types and privacy-safe enums; generate frontend types from the same contract. Keep private specifications out of public DTO serialization.
- Future `services/benchmark-ingest`: isolated authenticated service and migrations for benchmark observations, trials, quarantine, and validation events. Do not extend the current unauthenticated local simulation service into public ingestion by default.
- Future web observation view: render instrumented observations with method/scope/quality/verification labels. Preserve the estimator UI's experimental-only validation and tests.

The merged design-only PR added no runtime code/data. M1 added the standalone offline core; M2 now implements a real CPU adapter with controlled, test-only wire fixtures and no automatically acquired binaries/models. M3–M7 remain unavailable. M2 cannot be marked empirically qualified until a later explicitly approved real run satisfies its completion evidence. Do not add invented benchmark records in any milestone.

## Acceptance matrix

### A. Execution and runtime correctness

1. A page load, health request, simulation, comparison, agent discovery, or report preview starts **no benchmark**. The user must explicitly approve a concrete local run plan.
2. Only the selected existing executable/artifact and one owned process tree are used. No shell interpolation, attach-to-existing-server behavior, model download, router/autoload, speculative decoding, arbitrary tools, or system modification occurs.
3. The pinned adapter rejects unknown runtime versions/capabilities before claiming comparable rates. It detects effective settings and records requested versus effective values; automatic fit adjustment cannot change context/offload unnoticed.
4. Three fresh-process trials follow `llama_cpp_text_fresh_v1`: one slot, fixed declared workload, no prior prompt cache. Actual counters are checked against the fixture/tokenizer's BOS and cache policy. Partial/early-stop/mismatched counts are flagged rather than rewritten.
5. Cancellation and startup/request/session deadlines stop only the owned process tree. No PID-reuse race, process-name kill, driver reset, privilege escalation, or automatic OOM retry is permitted.
6. On crash or sensor failure, a typed outcome remains available locally. No invalid/partial trial enters successful-protocol summaries. Attempt counts and failures remain visible.

### B. Measurement definitions and mathematical tests

1. Verify actual metric provenance: GPU used bytes, root-process RSS/working set, processed-prompt rate, generated-token rate, token-event TTFT, startup-to-ready duration, native model-load duration when supported, and effective configuration. Each has an independent availability/method/scope; one unavailable metric does not turn another into an estimate.
2. Pinned timing-parser tests cover `cache_n`, `prompt_n`, `prompt_ms`, `predicted_n`, and `predicted_ms`. Prompt rate uses processed tokens; generation uses `predicted_n - 1` decode steps for this pin with speculation off. Do not reuse formulas blindly for another runtime version.
3. Zero/negative/non-finite durations, missing counters, zero decode steps, runtime clamps, and implausible wire values produce invalid/unavailable observations. Generation durations at or below the pin's one-microsecond clamp/resolution cannot produce a valid rate.
4. SSE tests include split frames, multiple events per read, begin/progress/control events, empty text with a real token, missing token events, early EOS, and interrupted streams. TTFT is client-observed token-event latency; token IDs/text are discarded after local parsing.
5. Memory-provider tests cover native units, device/process attribution, missing PID entries, permission failures, sentinel values, gaps, and process exit. Missing process information never means zero memory usage.
6. Peak tests demonstrate that sampling can miss a short-lived peak; reports say **sampled maximum** and include interval/gap/window metadata. Optional kernel high-watermarks use separate definitions. Summed RSS is not labeled unique physical RAM, and device totals/deltas are not labeled process memory.
7. Apple/unified-memory tests reject a fabricated dedicated-VRAM value or sum of overlapping CPU/GPU counters. An external agent cannot substitute its own Metal allocations for the runtime's allocations.
8. Summary tests include all attempts, valid-sample count, median/min/max, and quality flags. No best-run selection, small-sample confidence interval, p95 claim, accuracy percentage, or calibrated evidence is fabricated.
9. Fake clocks/provider values are confined to clearly marked unit-test data. Test-only reports are rejected by production submission/ingestion paths and cannot populate a benchmark dataset.

### C. Privacy and explicit approval

1. Seed private test inputs with canary prompts/completions, token arrays, paths, file basenames, serials, device UUIDs, PCI/MAC identifiers, hostnames, process IDs, credentials, and raw-log messages. None may appear in an exported report, network body/incidental header, filename, URL/query, exception sent to the service, stored quarantine record, published view, or test artifact intended for upload. The one transport exception is the deliberately configured opaque upload credential in Authorization: test that it is sent only there, is not hardware-derived, and never appears in report data, previews, logs, or public records. Local runtime session credentials must never reach the upload service.
2. Unknown fields are rejected recursively. Provider-to-report conversion is an allowlist projection into a closed schema, with no generic metadata/log/attachment channel. The scanner is tested as defense in depth rather than the primary boundary.
3. No hardware-derived hashes, stable installation ID, participant fingerprint, or private-artifact hash is emitted. A public artifact identity must match the approved public catalog; unmatched/private models remain local-only. Hardware export is coarse descriptive metadata, not raw identifying strings.
4. Run the controller/report/preview tests with non-loopback DNS and socket operations trapped. They must make no external network attempt, including connectivity probes, telemetry, SDK auto-downloads, endpoint discovery, or pre-approval TLS handshakes.
5. Upload cannot occur without explicit approval of the **exact** sanitized bytes, digest, destination, schema, and private-quarantine visibility. Mutating any of them invalidates the approval. A local Run or Export action is insufficient.
6. Approval is one-use and in memory, never preselected, remembered, inferred from elapsed time, or resumed after restart. Redirects and attachments are refused. Timeouts are unknown delivery status; retries require explicit reapproval of the same idempotent report/body.
7. Upload approval does not authorize public publication. Publication needs a separate review action, and the UI discloses that public copies cannot be recalled reliably. Ingestion/reverse-proxy logging tests verify that source addresses and credentials are not retained in benchmark records/public logs.
8. A user who declines upload obtains the same local measurements/report. Removing or not installing the uploader leaves local benchmarking functional.

### D. Storage, evidence, and integration

1. Existing `/simulate` and `/compare` continue returning experimental estimates; submitting an observation cannot rewrite an old prediction or relabel synthetic examples as measured.
2. Observations have distinct record types and storage. “Community reported / unverified” stays visible even after schema checks; binary signatures or plausible counters do not prove a real run.
3. Ingestion validates bounded schema/version/size/depth/counts, metric status/unit/scope/method, protocol consistency, and privacy policy. Rejected input persists no report. Retries with the same report ID and identical bytes are idempotent; different bytes under the same ID conflict.
4. Quarantine/status access is authorized. Public listing exposes only approved sanitized data and never sensitive receipt credentials. Validation/publication events are append-only; retention/deletion policy is reviewed before service launch.
5. Real reports are never generated from hardcoded test metrics. No automatic calibration or accuracy claim is introduced. Future calibration must align allocation versus residency/phase/headroom semantics and use independent empirical validation and held-out device-family evaluation.

## Platform qualification targets

All rows are **planned**, not completed measurements. Record exact tested runtime/provider/OS/driver versions locally during implementation and publish only the approved non-identifying subset.

| Target | Required exercised capabilities | Required unavailable/negative cases |
| --- | --- | --- |
| Linux x86_64 CPU | All timing fields available from the supported adapter; RSS; exact input/output/cache counters | GPU not applicable; no model download; absent native model-load timer explicit |
| Linux NVIDIA CUDA, one supported discrete GPU | Process-used GPU bytes, RSS, native timing metrics, sample cadence and owned-device mapping | Missing NVML/permission/PID data; sentinel; device-global contention; unsupported MIG/MPS/vGPU |
| Linux AMD HIP/Vulkan, one AMD SMI-supported discrete GPU | VRAM process field correctly separated from GTT/CPU; RSS/timings; actual provider/driver matrix | Unsupported consumer/APU counters, denied access, differing AMD SMI layouts, unknown versions |
| Apple Silicon macOS Metal | RSS/footprint methods labeled distinctly; timing metrics; unified-memory semantics | Dedicated VRAM not applicable; stock runtime without Metal hook explicitly unavailable; hook validated in-process before advertising that metric |
| Windows CPU/NVIDIA/AMD | Working-set semantics, process lifecycle, timing metrics, and applicable driver capabilities | NVML WDDM unavailable memory; unimplemented AMD per-process provider; no implied cross-platform memory equivalence |

Supported v0.2 capabilities require real qualification on the advertised platforms. Unit tests alone cannot mark a sensor/platform verified. If access to hardware is unavailable, keep that provider experimental/unqualified and document unavailable fields; do not fill the matrix with invented results.

## Test and rollout strategy

An [opt-in Actions qualification workflow](M2_ACTIONS_QUALIFICATION.md) is prepared for maintainers without local Linux hardware. It requires separate explicit authorization and execution dispatches, is disabled by default, and does not publish observations or qualify a platform through ordinary CI. No real execution is performed by its preparation PR.

[M2.1](M2_1_PRIVATE_EVIDENCE.md) adds a qualification-specific retention scope for a fixed closed schema in a private repository, default off. This is outside the agent uploader and does not implement M5/M6 or authorize community submission. Future M5 uploads still require the exact-byte/destination/visibility approval described below. Synthetic tests and schema-valid claims never certify instrument authenticity or accuracy.

- **Ordinary CI:** deterministic parser/clock/provider, privacy, approval, schema, migration, HTTP, and UI tests. Network is denied for measurement/preview tests. No public uploads or model-sized downloads run automatically.
- **Opt-in runtime integration:** a manually enabled local/CI job uses an explicitly supplied, licensed small artifact and records the reproducible configuration. Disable upload credentials/transport. Real measurement results are not promoted to a public benchmark dataset by a test job.
- **Manual hardware qualification:** one provider at a time, with count/window/availability checks and all failures retained. Validate the measurement method against the documented source/counters before comparing speed across machines. Do not claim instrument accuracy from an arbitrary tolerance or test pass.
- **Upload pilot:** separately approved private service only, small reviewed report schemas, no public listing. Exercise preview tampering, destination changes, timeout ambiguity, auth/rate limits, privacy rejection, and duplicate reports before enabling real submissions.
- **Publication:** gated separately by the user's per-report approval, service privacy review, licensing/retention policy, and visible unverified status. No automatic estimator calibration or public accuracy claims.

## v0.2 release exit criteria

M0–M7 are reviewed for the capabilities actually advertised; CPU and the first supported discrete-GPU provider have real qualification evidence; AMD/Apple/Windows capability gaps are explicit. All privacy/approval tests pass, experimental predictions remain separate, unknown metrics remain null with reasons, and no fabricated dataset or performance claim is included. A fresh installation works without uploader credentials, and an upload cannot occur through the default local workflow.

Advanced multi-GPU/concurrency, SSD-offload performance, calibrated prediction models, independent laboratory verification, richer warm-inference protocols, and public benchmark rankings require later separately reviewed work. The product v0.1.0 release is not blocked on implementing this roadmap.
