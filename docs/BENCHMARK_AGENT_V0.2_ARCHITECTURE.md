# Community Benchmark Agent v0.2 — proposed technical architecture

**M1 merged; M2 CPU adapter implemented for review, real qualification pending.** The [M2 guide](BENCHMARK_AGENT_M2.md) documents the actual pinned adapter, guardian, counters/SSE/RSS methods, local-only profile, unsupported native-load timing, partial effective settings, and remaining security/scientific limits. No real runtime/model was available or downloaded. Automated fixtures remain test-only; they do not qualify platforms or create a benchmark dataset. Upload/ingestion and GPU providers remain future work. The [M1 guide](BENCHMARK_AGENT_M1.md) records the original offline core; all measurement/platform targets below still require real qualification before support claims.

## 1. Purpose and boundaries

Add opt-in local observations alongside the experimental estimator. Initially run one locally installed **llama.cpp** server, one local model, one request slot, and at most one accelerator. Measure memory usage, prompt processing, token generation, first-token latency, startup/model loading, and the effective runtime configuration. Preserve missing data and uncertainty instead of substituting estimates or zeros.

Keep these record types separate:

| Record | Meaning | Destination |
| --- | --- | --- |
| `experimental_estimate` | Existing deterministic calculation under supplied assumptions | Existing simulation API and `predictions`; always experimental |
| `benchmark_observation` | Instrumented local run with metric-specific method, scope, status, and provenance | New local report; optionally submitted after approval |
| Community observation, unverified | A submitted measurement claim whose client/hardware authenticity is not independently established | Private quarantine and, only with separate publication approval, an explicitly unverified community view |
| Independently verified measurement / calibrated prediction | Requires controlled reproduction / independent held-out evaluation | Future work; never inferred from an upload, test pass, binary signature, or number of submissions |

“Measured” describes an observation's acquisition method. It does not certify a contributor's machine, prove external reproducibility, or validate prediction accuracy. Redacted hardware metadata limits configuration matching; that limitation must travel with the record.

There is no automatic benchmark, model/runtime download, telemetry, account/device registration, scheduled run, background upload, multi-GPU run, or automatic promotion of estimator evidence. Custom prompts and private model artifacts can be used only in a later, explicitly local-only profile; v0.2 community submissions use a reviewed public fixture suite and public model catalog.

## 2. Components and data flow

Use a Python agent under future `agents/benchmark`, sharing a future typed `packages/benchmark_schema`. Reuse Pydantic/JSON Schema and generated TypeScript contracts, not the simulation response model. The measurement core depends on neither PostgreSQL nor the hosted service.

```mermaid
flowchart TD
    A[Explicit local run approval] --> B[Private run specification]
    B --> C[Owned llama.cpp process on loopback]
    C --> D[Timing parser and memory samplers]
    D --> E[Allowlisted report builder]
    E --> F[Local report and exact payload preview]
    F --> G[Explicit one-shot upload approval]
    G --> H[Separate uploader]
    H --> I[Private ingestion quarantine]
    I --> J[Schema and protocol validation]
    J --> K[Separate publication approval]
    K --> L[Community observations marked unverified]
    M[Experimental estimator] --> N[Existing experimental predictions]
```

### Module responsibilities

- **Run controller:** owns cancellation, phase transitions, timeouts, and child-process lifetime. It never attaches to an existing user server or kills a process by name.
- **llama.cpp adapter:** validates a pinned runtime's capabilities, constructs an argument list with `shell=False`, starts a direct model server, authenticates loopback requests with a fresh session key, parses counters/events, and verifies effective settings. No raw command line, environment, process logs, or model path enters a report.
- **Sensor providers:** return typed observations for the owned process/device. PID, process creation identity, device handles, and any private mapping keys exist transiently to prevent PID/device misattribution; they are never exported or used as stable participant IDs.
- **Report builder:** constructs a new closed, allowlisted object from typed primitives. It has no generic “metadata”, raw-log, attachment, or arbitrary-dictionary escape hatch.
- **Preview/approval controller:** freezes the exact sanitized bytes, their digest, destination, and intended visibility. It cannot authorize a later modified payload.
- **Uploader:** a separate optional component, inaccessible from the measurement path. Non-loopback DNS/network activity is forbidden until approval. No persistent upload queue or automatic retry.
- **Future ingestion service:** separate from the current local simulation API. It authenticates/rate-limits submissions, quarantines them, validates protocols, and keeps unverified observations separate from validated data.

The UI may eventually start a local agent through an authenticated local bridge. Read-only page loads and existing `/simulate` or `/compare` calls must never start benchmarks. v0.2's first implementation is a CLI; browser integration follows the same approval contract.

The separate [M2.1 Actions qualification UI](M2_1_PRIVATE_EVIDENCE.md) adds an explicit, default-off retention authorization for a fixed schema/destination before values exist. It can retain one sanitized summary privately for one day after verified maintainer approvals and live visibility checks. This qualification-only tooling is outside the agent and the future M5 uploader; it grants no community eligibility, exact-byte upload capability, publication, ingestion or calibration permission. The local agent consent/upload contract and the future per-payload approval rules below remain unchanged.

## 3. Reference runtime and benchmark protocol

The first adapter targets the reviewed llama.cpp **v0.8.0**, commit `8642541b255bfb5dc39cd351a178be09013a55d6`. Additional versions require their own parser fixtures and validation matrix; unknown versions are not silently interpreted using this adapter.

### Default protocol: `llama_cpp_text_fresh_v1`

1. User selects an existing trusted binary, existing local GGUF artifact, supported backend, and one device or CPU. Show the local execution plan, time budget, resource use, and privacy boundary. Explicit **Run** approval is required before execution; it grants no upload permission.
2. For community eligibility, match the artifact against a reviewed **public** catalog entry with public revision/digest, quantization, and artifact bytes. Do not export names, paths, or hashes of unmatched/private artifacts. The public catalog and licensed fixture text must be created/reviewed during implementation; existing synthetic MVP examples cannot serve as measured artifacts.
3. Attempt **three independent trials**, each with a fresh owned server process. No in-process warm-up or previous prompt cache is used in this first protocol. This measures a first-request profile, not steady-state warmed inference. OS file cache, driver initialization, JIT state, and thermal history are recorded as unknown unless actually observed; “fresh process” never means proven cold disk/cache.
4. Request one slot, context 4,096, logical batch 512, microbatch 128; use a reviewed token-array fixture containing exactly 512 input tokens including the catalog-specific BOS policy and request 128 generated tokens. These numbers are **protocol parameters, not benchmark results**. Tokenization occurs locally. Token IDs and text never enter the shareable report.
5. Use native `/completion` streaming, `cache_prompt: false`, `return_tokens: true`, greedy sampling, a fixed recorded seed, `ignore_eos: true`, and no custom stop strings. Check actual processed/generated counts and cache counters. A mismatch is a protocol failure, not a reason to replace actual counts with requested counts.
6. Disable speculative decoding, routing/autoload, remote model URLs, tools, remote adapters, sleep/reload behavior, and automatic fit adjustment. Explicit `--fit off` prevents the runtime changing the requested workload. CPU uses `--device none`, zero GPU layers, and CPU KV. Accelerator profiles select one backend device and an explicit requested layer/KV placement; preserve requested and confirmed effective settings separately. Unverifiable effective settings make the run ineligible for configuration-matched comparison.
7. Bind only to `127.0.0.1` on a fresh port. Pass the random session API key through the supported private environment mechanism, not report data. Supply only a reviewed child environment; reject inherited runtime/device overrides rather than silently changing the workload. Restrict endpoints to health, tokenization, and native completion; no file-download/upload/router features.
8. Start sensors as soon as the owned process exists. Observe startup/loading, readiness, prompt processing, generation, completion, and shutdown with monotonic timestamps. Stop after three trials, cancellation, a safety/resource failure, or the session budget. Do not retry an OOM or crash automatically.

Default limits: 120 seconds startup-to-ready, 180 seconds per inference request, 900 seconds per session, and five seconds for graceful shutdown before terminating only the owned process tree. Overrides require a new run-plan confirmation. No elevation, driver installation/reset, cache flushing, clock/power changes, or system tuning is performed.

The controller uses `time.perf_counter_ns()` for local durations. Export relative elapsed durations, not absolute monotonic counters, uptime, or precise host wall-clock timestamps. Round displayed values according to measured resolution while retaining appropriately typed source quantities.

## 4. Metric definitions and uncertainty

Each metric carries `status`, `value` or null, `unit`, `method`, `scope`, `phase`, sampling/clock metadata, and quality flags. Status is one of `valid`, `unavailable`, `not_applicable`, `invalid`, or `incomplete`; reason codes are closed enums. Unknown/missing/unsupported is **never zero**, infinity, a guessed value, or an analytical fallback labeled measured.

| Metric | Definition for the reference protocol | Required caveats |
| --- | --- | --- |
| Process GPU used bytes | Driver-reported GPU memory attributed to the owned runtime process/device, sampled by a supported provider | Driver accounting, context overhead, OS support, and sampling resolution affect meaning. Do not call an allocator count physical residency or a sampled maximum the true peak. |
| Device GPU used bytes | Optional separate device-wide baseline and sampled maximum | Includes other applications/driver allocations. Never substitute it, or a baseline-subtracted delta, for process usage. |
| System RAM usage | Owned runtime root-process RSS/working set in bytes, sampled per phase | Includes shared/file-backed pages; not unique physical ownership. Detect child processes and flag incomplete scope rather than blindly summing RSS. Optional PSS/USS/native high-watermark are distinct methods, never silently interchangeable. |
| Prompt-processing rate | For this pin: `1000 * timings.prompt_n / timings.prompt_ms`, where `prompt_n` is **processed**, not cached or requested, tokens | Require finite positive duration and verified counts. Record `cache_n`; default protocol requires zero cache reuse. This is the runtime's prompt phase, not pure GPU-kernel time or end-to-end request throughput. |
| Generation rate | For this pin with speculation disabled: `1000 * max(predicted_n - 1, 0) / predicted_ms` | The first token comes from the final prompt batch's logits; the pin counts later decode steps. Store generated count and decode-step count separately. Require at least two generated tokens and a meaningful duration; the runtime's 1-microsecond clamp must not become a credible high speed. |
| Time to first token | Parent monotonic time from sending the request until receiving the first valid generated-token SSE event | Exclude progress/begin/control events. Includes loopback, queueing, prefill, sampling, and buffering. Token batching gives an observation upper bound; it is not device-only TTFT. If token events are unavailable, TTFT is unavailable; a first-visible-text latency is a different optional metric. |
| Startup-to-ready time | Monotonic span from child launch to the first authenticated health response confirming that model initialization is ready | Includes process startup, driver/runtime initialization, file mapping/loading, and polling delay. Label `startup_to_ready_ms`; it is not pure weight-read time. Report readiness polling interval. |
| Native model-load time | Separate value only if the pinned runtime exposes a documented model-load duration | Preserve the runtime definition and resolution. If unavailable, null with a reason; do not relabel startup-to-ready time as native model-load time. Lazy mmap/page faults may occur later regardless. |

Check consistency with native reported rates using the adapter's documented rounding/resolution tolerance; a parser/version mismatch invalidates the metric. Do not infer tokens from character counts or concatenate timings from incompatible runtime versions. The upstream README's illustrative timing values are not test measurements for this project; adapter semantics come from the pinned implementation.

### Sampling and summaries

- Default memory polling is **100 ms**. Record requested interval, actual sample count, valid/missing samples, observed window, and actual inter-sample gaps. Sampling can miss short-lived peaks and incurs overhead. Optional native high-watermarks retain their separate lifetime/phase semantics and unit granularity.
- Report sampled maxima and per-trial timings. Summarize valid comparable trials with count, median, min, and max. With three trials, do not invent confidence intervals, p95 latency, accuracy percentages, or interval-coverage claims.
- Keep all attempted trial outcomes, including OOM, cancellation, timeout, and parser failure. Partial observations retain incomplete-window flags; they are excluded from successful-protocol aggregates and rankings. A failed run never becomes throughput zero or an omitted failure hidden by a best-run summary.
- Byte quantities must be finite exact integers within the declared wire range; provider sentinels, impossible values, and unsupported counters become unavailable/invalid. Never convert `NVML_VALUE_NOT_AVAILABLE` into a huge memory number. Rates/durations must be finite and carry their clock/counter resolution.
- On unified/shared memory, do not add RAM RSS, Metal allocation counts, and a supposed independent VRAM pool. These may overlap. Record memory model and accounting scope explicitly.

## 5. Platform/provider plan

All providers are optional, versioned capability adapters. Discovery and errors are fail-closed; missing permissions or unsupported APIs do not trigger installation/elevation. Use structured APIs, not scraped human-readable CLI output, as the primary source. Any device-to-runtime matching keys remain private/transient and are discarded before report construction.

| Platform/backend target | Host memory | GPU memory plan | Limits and fallback |
| --- | --- | --- | --- |
| Linux CPU | psutil/OS root-process RSS | `not_applicable` for a CPU-only run | PSS/USS optional when available. No device usage is inferred from weights or RAM. |
| Linux NVIDIA CUDA | RSS | NVML process accounting for the selected device; optional separately scoped device-total counters | Match owned PID plus process identity and selected device. Missing PID data is not zero. MIG, MPS, vGPU, and multi-GPU are outside the first provider profile. |
| Windows NVIDIA / CPU | Working set via supported process API | NVML only where the driver mode actually reports per-process bytes | WDDM can return unavailable memory counters. Retain timings/host RAM and mark GPU metric unavailable; do not borrow device totals. |
| Linux AMD HIP/Vulkan | RSS | AMD SMI process list's documented `memory_usage.vram_mem`, where supported; GTT/CPU memory remain separate | Driver, card, kernel, and permission coverage varies. Consumer cards/APUs may lack reliable per-process VRAM. No numeric fallback from the estimator. |
| Windows AMD | Working set | Dedicated per-process GPU accounting deferred until a supported non-privileged provider is validated | Timings and host RAM can still work. Return an explicit unavailable GPU capability rather than claiming parity with Linux AMD SMI. |
| Apple Silicon macOS Metal | RSS; optional separately labeled process footprint if supported | Dedicated VRAM is `not_applicable`. A future in-process Metal resource-allocation hook may expose a distinct shared-memory allocation metric | A separate agent's own `MTLDevice.currentAllocatedSize` cannot be assumed to describe llama.cpp's resources. Stock servers without a validated hook report GPU allocation unavailable. No fabricated VRAM/RAM split or addition of overlapping values. |

The initial platform work is CPU first, then NVIDIA, then AMD and Apple. “Supported platform” is a per-metric capability matrix with tested versions, not a promise that every sensor works. Unknown driver/runtime/provider versions are visible; provider failure must not invalidate otherwise valid independently measured timings.

## 6. Privacy contract and report interfaces

### Private inputs versus exportable data

`PrivateRunSpec` is local-only and contains the selected executable/model locations, local fixture/token buffers, private device locator, ephemeral process identity, and session credentials. It is not serializable by the report schema. Do not persist raw prompts, completions, token-ID arrays, command lines, environment dumps, raw SDK structures, or runtime logs by default. Parse any needed counters in bounded memory and discard the raw source.

`BenchmarkObservation` is a separate closed DTO. Allow only:

- Schema/protocol/agent versions; a fresh random report ID per run set, unrelated to a user, installation, or device.
- Parsed runtime name, public commit/release and bounded build-option enums; never verbatim `--version`, hostnames, compiler paths, or raw build strings.
- A matched public model catalog reference, public revision/digest, quantization, artifact bytes, and validated architectural metadata. Unmatched/private artifacts are local-only; do not export their hashes, basenames, labels, or local revisions.
- Effective/requested workload and runtime configuration: counts, context, batch/microbatch, slot count, precision, explicit offload counts/settings, backend, memory model, and cache policy. No raw argv or environment values.
- Coarse, non-unique hardware descriptions: vendor/family/architecture enums, CPU ISA, logical-core/capacity buckets, and optional typed power-limit metadata with scope. No raw product/device strings or hardware-identifying IDs. This intentionally limits external configuration matching and must be marked `reproducibility: redacted_partial`.
- Per-trial metric observations, finite counters/durations, sampling metadata, outcome/reason enums, and quality flags. No free-text notes or arbitrary attachments.

Forbidden in report content, nested objects, URLs/queries, filenames, errors, attachments, and incidental headers: prompt/completion content or derived user-prompt hashes; model files or excerpts; serials; UUIDs of hardware; PCI bus/device identifiers; MAC addresses; host/machine/installation IDs; account names; personal paths; process IDs; raw logs; report-embedded secrets; and hashes/pseudonyms derived from any forbidden hardware identifier. Hardware-identifying data is also forbidden in authentication credentials and headers. A deliberately configured **opaque** upload credential may be sent only in the Authorization header; it is never report data, a device identity, a preview/export field, a URL parameter, or a logged value. No ambient cookies, local session keys, or arbitrary inherited headers are forwarded. No permanent installation or participant fingerprint is generated. Public artifact hashes identify reviewed public model content, not a machine; they are not hashes of arbitrary private files.

Reject unknown fields recursively. Construct the DTO by allowlist first, then run schema validation and a defense-in-depth privacy scanner; regex redaction alone is not a privacy boundary. Sensor adapters cannot hand raw dictionaries to the builder. Provider exceptions become bounded reason enums, not uploaded exception messages.

Metadata combinations can still aid reidentification; call this data minimization, not guaranteed anonymity. The uploader necessarily contacts a server that can observe a source network address. Ingestion/proxy configuration must avoid retaining or publishing those addresses and sensitive headers; disclose the transport exposure in the approval view.

### Metric and storage contracts

`MetricObservation` has a recognized metric ID, status, nullable value, unit, method/provider version, scope, phase, observed window, sample count/resolution, and closed quality/reason enums. A valid metric requires a non-null observed value, source evidence, and a matching definition. Unavailable, not-applicable, or invalid metrics have null values and explicit reasons. An incomplete metric may retain an actually observed partial-window value with its incomplete scope; it is excluded from complete-run summaries. Test-double observations are permanently marked test-only and rejected from production submission paths.

Write a sanitized local report only after schema/privacy validation, using a user-controlled local destination, restrictive permissions where supported, and atomic replacement. Local export is not upload permission. Keep unsanitized diagnostics in memory by default; do not create a raw-log bundle or include it in support/report submissions.

Future database migrations introduce separate `benchmark_runs`/trial/observation records and quarantine/validation events. Do not insert observations into `predictions`, rewrite existing snapshots, or reinterpret the estimator's synthetic examples. Keep local predictions experimental and create a separate future observation UI; its existing experimental-only response guard remains intact.

## 7. Explicit approval and upload state machine

```text
idle -> run-plan review -> explicit run approval -> measuring -> local report
local report -> sanitized preview -> explicit upload approval -> one send
one send -> quarantined receipt | rejected | unknown delivery status
quarantined receipt -> optional separate publication approval -> community view
```

Measurement/reporting works offline except owned loopback traffic. No non-loopback socket or DNS request is permitted during discovery, measurement, export, or preview. The runtime itself is trusted executable code: constrain supported flags/builds and use available sandboxing, but do not claim an arbitrary third-party binary cannot perform network I/O merely because the agent's uploader is disabled.

The preview shows the exact JSON bytes, complete field list, metric scopes/missing fields, payload digest/size, destination host, account/transport identity if used, and intended visibility. Approval binds those immutable bytes, destination, schema, and quarantine-only visibility. A changed payload/destination or restarted agent invalidates approval. No remembered consent, preselected upload choice, batch grant, hidden retry, or background resume exists in v0.2.

The uploader accepts a one-use in-memory approval capability, verifies the payload digest immediately before sending, uses certificate-verified HTTPS to an explicitly configured approved service (no URL userinfo, query, or fragment), sends only allowlisted transport headers, refuses redirects and attachments, and submits one bounded JSON report. A timeout has **unknown delivery status**; a user may explicitly reapprove the identical report ID/body for an idempotent retry. No new report ID is generated to disguise a retry.

Uploading to private quarantine does not approve public publication. Publication needs a separate explicit action bound to the same sanitized report; a public record may be copied elsewhere, so later deletion cannot promise recall of copies. No ingestion/publication service is deployed in this PR.

## 8. Future ingestion, evidence, and validation

A separately secured service may add `POST /api/v1/benchmark-submissions`; this is a proposal, not a route in the current local API. The endpoint accepts only the versioned public DTO, enforces size/depth/count bounds, authenticates and rate-limits clients without adding device IDs, checks idempotency on random report ID plus exact payload digest, and returns a quarantine receipt. Credentials are transport configuration and never report data. Receipt/status access must be authorized and must not become public record enumeration.

Validate schema, privacy allowlists, recognized adapter/protocol versions, source methods/units, count/timing consistency, effective configuration, cache conditions, metric status, and trial outcomes. Malformed or privacy-violating input is rejected; unverifiable data is quarantined rather than promoted. Client counters can be forged: signatures, hashes, and plausibility checks do not prove a real hardware run. Publish permitted data only as community-reported, unverified observations unless independently reproduced.

No upload changes the evidence class of an existing prediction. Future calibration requires independent ground truth, comparable configurations and scopes, held-out device-family evaluation, uncertainty coverage analysis, and published failures/limitations. In particular, do not compare measured RSS/driver-used peaks blindly to estimator `required_bytes`, which includes reserved headroom and different allocation assumptions. Align accounting scope and phase first; redacted metadata can make matching impossible. Accuracy percentages remain prohibited without the separate empirical validation program.

## 9. Sources reviewed for this design

Retrieved 2026-10-31. These sources establish API semantics, not measured support for this project. Implementation must pin and test provider packages/OS/driver versions separately.

- [Pinned llama.cpp server protocol](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/README.md): native completion, cache counters, token events, API keys, and health.
- [Pinned timing definitions](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/server-common.h#L406) and [JSON serialization](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/server-common.cpp#L141): processed prompt tokens and generated-token-minus-one decode steps.
- [NVIDIA NVML header](https://github.com/NVIDIA/go-nvml/blob/1a1e86da474d340d7cf58274588f4a4afc8772e7/pkg/nvml/nvml.h): process-used GPU bytes and unavailable WDDM counters.
- [AMD SMI process interface](https://github.com/ROCm/amdsmi/blob/8c5d4990cbe45dc99bd0d0b4cc265506b021f8f5/py-interface/amdsmi_interface.py): process list and distinct VRAM/GTT/CPU fields. Names and PIDs in SDK output must not be copied into reports.
- [Apple Metal currentAllocatedSize](https://developer.apple.com/documentation/metal/mtldevice/currentallocatedsize) and [hasUnifiedMemory](https://developer.apple.com/documentation/metal/mtldevice/hasunifiedmemory): allocator/device resource semantics and unified-memory limits.
- [psutil process memory definitions](https://github.com/giampaolo/psutil/blob/c24bae0a977d31f79ac820f3d18cfb33e1465a32/docs/api.rst): RSS, working set, PSS/USS, and platform-dependent memory meanings.

See the [implementation roadmap and acceptance criteria](BENCHMARK_AGENT_V0.2_ROADMAP.md). The [v0.1 MVP architecture](ARCHITECTURE.md) and experimental-evidence contract remain unchanged.
