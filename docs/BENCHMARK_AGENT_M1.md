# Community Benchmark Agent M1 — offline implementation

Historical M1 behavior at 0.2.0a1 is recorded below. The default offline adapter remains available; current 0.2.0a2 adds the opt-in [M2 adapter](BENCHMARK_AGENT_M2.md). The M1 JSON Schema is frozen; `scripts/export_benchmark_schema.py` now generates the separate M2 schema. M2 accepts legacy M1 reports and omits new fields when explicitly re-exporting that wire version; M2 runtime observations cannot masquerade as M1 reports. Existing files are never rewritten automatically.

M1 adds `agents/benchmark` (`lahl-benchmark-agent`, import `lahl_benchmark`) and `packages/benchmark_schema` (`lahl-benchmark-schema`). Both are development version **0.2.0a1**, Apache-2.0, and install independently of the estimator/API/database/frontend. No package or product release is published. The [agent README](../agents/benchmark/README.md) provides installation and CLI commands.

## Delivered boundary

- A private immutable run plan, explicit one-use consent, cooperative controller, and typed runtime/sensor extension points.
- A closed local-only report, bounded JSON import, privacy validation, exact canonical-byte preview, and restrictive atomic local export.
- Static capability discovery and plan review that probe neither hardware nor selected files. `run` requires an explicit terminal action but returns `not_run` because no measurement adapter is implemented.
- An explicitly disabled `upload` command. There is **no HTTP client, socket, subprocess launch, downloader, uploader, ingestion API, database migration, or benchmark dataset** in the M1 implementation.

This is the first implementation milestone after the merged design. The M0 public fixture/model-catalog licensing review remains a gate **before M2 execution/community eligibility**; no licensed fixture or model catalog is invented here. Existing synthetic estimator examples cannot become benchmark inputs or measurements. Maintainers still review the schema/design through this PR; implementing M1 does not assert final approval of a future public submission contract.

## Execution and consent contract

`PrivateRunSpec` contains selected paths, private device locator, immutable requested counts/settings, and limits. Its repr hides fields. It has no report serializer; callers must never use generic dataclass serialization on private objects. Plan review intentionally displays escaped paths locally; reports/errors never do. Paths cannot be URLs, network shares, or terminal control sequences. M1 does not check their existence or execute/probe them; M2 must validate trusted existing binaries/artifacts after appropriate run consent.

`RunController.approve(spec, confirmed=True)` is for a **trusted local UI/CLI only after an affirmative user action on the displayed plan**. It is not an authentication boundary against arbitrary Python code in the same process. There is no default consent parameter. The CLI requires a live input/output terminal and exact `RUN` confirmation; it has no noninteractive consent flag. Decline revokes pending approval. The opaque approval is in memory, expires after 300 seconds, and binds executable/model locations, device locator, every requested setting, and every limit. Changing/reapproving a plan revokes the prior approval; failed matching and successful consumption both consume it. Approvals cannot be reused across controllers/restarts. A lock prevents concurrent execution or approval during an active run.

Default limits are startup 120 s, request 180 s, session 900 s, and cleanup 5 s. Core control uses monotonic nanoseconds for deadlines, **never as substitute benchmark measurements**. `Control.bounded()` gives future adapters a startup/request sub-budget capped by the session. The controller checks before/after callbacks and isolates sensor failures. It always invokes adapter cleanup and closes attempted providers, including after cancellation. Cleanup gets its own uncancelled budget. The first failed/cancelled/timed-out trial ends the run; no automatic retry. All attempted trials remain visible. Complete-window observations become `incomplete` on a failed attempt; failures never become throughput zero.

**M1 deadlines are cooperative:** Python callbacks must check their control object and bound I/O. The controller cannot preempt a hung callback. No subprocess is shipped, so there is no claimed owned-process termination implementation yet. M2 must implement and test hard process-tree deadlines, PID reuse checks, signal/cancellation paths, trusted environment/argv, loopback authentication, and pinned runtime parsing before executing benchmarks. A third-party binary is trusted executable code; absence of an agent uploader is not an OS network sandbox.

`RuntimeAdapter.run_trial(spec, control, on_started)` must synchronously notify exactly once after launching its owned runtime. `OwnedRuntime` carries PID, OS creation identity, and optional device locator **privately**, never in the report. Only then does the controller start `SensorProvider`s. Providers declare disjoint metric IDs; observations must be typed `MetricObservation` instances, not raw SDK dictionaries. Revalidation rejects unknown/duplicate/undeclared channels. Adapter/provider errors become closed reason enums without raw messages, paths, or logs. Test-only adapters/providers/clocks make observations and the whole report test-only; this marking is sticky in the controller. Production preview/export reject such reports.

## Local data contract and scientific limits

The checked-in [JSON Schema](benchmark-agent-m1-report.schema.json) is generated by `uv run python scripts/export_benchmark_schema.py` and drift-checked in CI. Pydantic semantic validators are also required; JSON Schema alone does not enforce all cross-field mathematics. It is an **alpha local contract**, not an ingestion/public API. Frontend types and observation rendering are deferred until a frontend consumer exists; the MVP OpenAPI contract is unchanged.

Every object rejects extra fields. The contract has no free-text notes, attachments, arbitrary metadata, raw runtime/build/product strings, prompt/completion/token arrays, model paths/basenames/hashes, command lines, process/device IDs, or credential fields. Model identity is always `withheld_m1`; coarse hardware enum fields default to unknown. The only UUID is a fresh random UUID4 per report; no hardware/installation identity is generated. A secondary scanner rejects path/URL/identifier patterns; the allowlist, rather than regex redaction, is the primary privacy boundary. JSON is limited to 64 KiB and 32 nesting levels; duplicate keys and non-finite values are rejected. Wire numbers stay within exact JavaScript integer range; bytes require exact nonnegative integers, and booleans/string coercion cannot become counts.

Each observation has independent status, nullable value, unit, accounting scope, recognized method, source, phase, and quality metadata. Unavailable/invalid/not-applicable fields have null values and bounded reasons. Missing process data is never zero or a device-total substitute. Memory observations require sampling count, missing count, interval, maximum gap, relative window, and `sampled_maximum` disclosure; a sampled maximum is not the true peak. Unified-memory reports reject dedicated GPU-memory values; overlapping RSS/resource counters must not be added.

Timing observations require clock resolution; startup-to-ready also requires polling interval and has a different method/scope from native model-load time. The reserved pinned llama.cpp rate contract requires actual uncached counters and checks `1000 * prompt_n / prompt_ms` and `1000 * (predicted_n - 1) / predicted_ms`. No generation rate is valid with fewer than two generated tokens or a duration at/below the pin's 0.001 ms clamp. **M1 has no acquisition/parser path for these fields**; mathematical validation cannot prove that imported numbers were observed. Numerical test examples are confined to explicitly marked Python test doubles, never stored as sample benchmark JSON or seed records.

All reports say `verification: unverified`, `reproducibility: redacted_partial`, `comparison_eligibility: ineligible_m1`, and `upload_status: disabled_m1`. Test reports say `evidence: none`; non-test observed values require `evidence: measured`, which describes acquisition claims only. An edited external JSON file can forge a claim; schema/digest checks provide no acquisition attestation. There are no empirical accuracy, calibration, platform-support, or cross-machine comparability claims. Per-trial summaries and actual counter/effective-setting validation await M2. No estimates are used as observations, and existing prediction snapshots/experimental-only UI validation remain unchanged.

## Preview and file safety

Canonical UTF-8 JSON uses sorted keys, compact separators, and no non-finite constants. Preview shows the **same bytes** written by export, their SHA-256 digest/size, and local-only/unverified status. The digest covers sanitized report bytes only; it is neither an artifact hash nor an identity. There is no upload destination or approval in M1. Export is never upload consent.

The exporter revalidates even constructed/copied Pydantic models and rejects test-only reports. It writes a private random-named 0600 temporary file in the selected directory, flushes/fsyncs it, atomically links it to a **new** destination, removes the temporary entry, and fsyncs the directory. Existing destinations/symlinks are not replaced; no process-global umask is changed. Final parent-directory symlinks are refused. Reads are bounded, nonblocking, regular-file-only, and refuse final symlinks. User-selected ancestor directories must be trusted; local filesystems/ACLs/backups/other privileged users remain outside the agent's confidentiality guarantee. If directory fsync fails after linking, a complete file may exist despite an error; review it before retrying with a new filename. There is no automatic retry.

Secure file I/O currently requires POSIX `dir_fd`, `O_NOFOLLOW`, hard links, and fsync support and otherwise fails closed. Linux is tested; Windows file preview/export and macOS filesystem behavior are unqualified. In-memory validation/preview and static planning have no OS sensor dependencies. No NVIDIA/AMD/Apple/CPU measurement platform is qualified by these tests.

## Tests and next gate

```bash
uv sync --frozen
uv run pytest -q agents/benchmark/tests packages/benchmark_schema/tests
uv run ruff check .
uv run ruff format --check .
uv run python scripts/export_benchmark_schema.py
git diff --exit-code -- docs/benchmark-agent-m1-report.schema.json
```

Agent tests trap **all socket creation, DNS resolution, and subprocess launch**, including swallowed attempts. They exercise consent mismatch/reuse/expiry/concurrency/decline, deadline/cancel/cleanup/failure accounting, typed provider isolation, privacy canaries, recursive unknown-field/property tests, numeric and metric-scope checks, exact preview/export bytes, permission/no-clobber/symlink/partial-write behavior, CLI errors and redirected consent refusal. CI also installs the standalone packages as wheels in a job without PostgreSQL/Node/FastAPI/SQLAlchemy/the estimator. Root CI retains the complete MVP/database/frontend/production-browser checks.

The [M1 verification record](BENCHMARK_AGENT_M1_VERIFICATION.md) records the actual commands, environment, results, and untested boundaries.

Next is **M2 CPU llama.cpp**: approve a licensed public fixture/catalog, implement the pinned direct-server adapter and bounded stream/counter parser, verify effective settings and actual token/cache counts, sample real owned-process RSS, prove cancellation and cleanup, then perform a manually opted-in real local run using a supplied artifact. M3/M4 sensors, M5 consent-bound uploader, and M6 quarantine service remain unavailable. Do not enable uploads or label a platform measured merely because the core tests pass.
