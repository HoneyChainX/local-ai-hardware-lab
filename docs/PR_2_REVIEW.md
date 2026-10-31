# PR #2 — technical and scientific review

Reviewed on 2026-10-31 against `docs/MVP_SPEC.md`, `docs/ARCHITECTURE.md`, and `docs/CODEX_TASK_001.md`. The reviewed implementation was commit `d0ecc115d6d8deb23ce71b9577e94c72274fcb5b`. Fixes belong to its existing `feat/mvp-foundation` branch; no pull requests were merged.

The first implementation's 62 tests did not expose the defects below. The revised estimator is **0.1.1**. Tests check software behavior and analytical formulas, not empirical prediction accuracy. There are no measurements, calibrated models, benchmark records, throughput predictions, or accuracy percentages in this review.

## Findings and reproducible regressions

No Critical issue was found. Each row identifies a concrete behavior or verification gap, its fix, and an executable regression. Test names below refer to `tests/test_review_regressions.py` (estimator), `tests/api/test_api_review.py` (API/storage), or `apps/web/tests/review.test.tsx` (frontend), unless another path is specified.

| ID | Severity | Problem and reproduction at the reviewed revision | Fix and executable verification |
| --- | --- | --- | --- |
| R01 | **High** | KV allocation ignored backend context padding. Set the first synthetic profile to 4,097 context tokens: raw KV was 537,001,984 bytes, but the pinned llama.cpp source rounds context to 256-token units. A conservative 4,352-token allocation needs 570,425,344 bytes. At a capacity equal to the old requirement, the original code reported support incorrectly. | Preserve the analytical baseline separately, budget a unified/per-slot allocation range for the pinned runtime, and expose the allocated context and policy. `test_non_aligned_llama_context_budgets_allocated_cells`, `test_padded_mha_gqa_mqa_and_concurrent_slots`, and `test_padding_prevents_false_positive_fit_at_capacity`. |
| R02 | **High** | The synthetic split profile received `supported_with_offload` from an arbitrary byte split. Total artifact size does not establish an actual tensor/layer partition. | Every arbitrary split now has unknown operational compatibility even if its arithmetic fits. Full GPU weights with CPU KV can retain conditional offload support; CPU-only allocations are not labeled GPU offload. `test_hypothetical_byte_split_does_not_establish_support`, `test_full_gpu_weights_with_cpu_kv_retains_offload_state`, and `test_cpu_allocation_is_not_labeled_gpu_offload`. |
| R03 | **High** | A JSON POST carrying `Host: untrusted.example` and `Origin: http://untrusted.example:8000` returned 200 and persisted data through the original API. With no Host restriction, a browser DNS-rebinding scenario could address the loopback service under an attacker-controlled origin. | Restrict Host to localhost/127.0.0.1, enforce explicit local origins, reject cross-site requests, and require JSON writes. `test_rebound_host_and_origin_cannot_persist_a_prediction`, `test_cross_site_json_post_cannot_write`, `test_rebound_host_is_rejected`, and positive `test_documented_local_origins_can_submit`. This is a local-service boundary, not authentication. |
| R04 | **Medium** | NaN JSON in a numeric field and 2,000-level nested JSON both produced HTTP 500 through the original handler. JSON validation errors could themselves fail during error encoding. Request bodies also lacked an application limit. | Bound actual streamed body bytes to 256 KiB, JSON depth to 64, reject non-finite JSON constants, and return controlled 422/413 errors before validation/storage. `test_malformed_numeric_or_deep_json_is_422_not_server_error` and `test_request_size_is_bounded_without_trusting_content_length`. Missing Content-Type was already rejected with 422 by the pinned FastAPI; the explicit 415 guard clarifies the contract rather than claiming a previous simple-request bypass. |
| R05 | **Medium** | An overhead bound of `10**100` was accepted, and declared dimensions could produce KV sizes beyond JavaScript's exact integer range. UI serialization could silently round values or turn Infinity into null. | Bound input memory components and derived KV allocation to 1 PiB; at most five components per budget keep sums within exact JS integers. Reject unsafe/non-finite browser values before serialization. `test_unbounded_overhead_rejected`, `test_derived_kv_bytes_remain_representable_in_browser`, and frontend `does not turn non-finite inputs into null metadata`. |
| R06 | **Medium** | A label containing NUL passed the request schema even though PostgreSQL JSONB cannot store it. A client input error became a storage failure. | Reject NUL in all profile text before database work; lone surrogates were already rejected by Pydantic. `test_postgres_incompatible_text_rejected_before_storage` and `test_nul_text_is_validation_error_and_rolls_back`. |
| R07 | **Medium** | Clearing the GPU vendor classified compatibility as unsupported, treating missing evidence as evidence of incompatibility. | Missing GPU profiles/vendors remain unknown; an explicitly incompatible vendor remains unsupported. `test_missing_vendor_is_unknown_not_incompatible`, plus existing unsupported-vendor tests. |
| R08 | **Medium** | Removing `model_artifacts.data` still left health reporting ready, because it checked only `predictions.id`. No migration-head check prevented new writes on an older schema. | Check the expected Alembic revision and every mapped table/column for readiness. Both write transactions require the matching revision. `test_health_checks_all_snapshot_tables`, `test_old_schema_cannot_serve_new_predictions`, and the migration round-trip test in `tests/api/test_api.py`. |
| R09 | **Medium** | Snapshots described as immutable accepted `UPDATE predictions SET data = '{}'::jsonb`. They could be overwritten outside the HTTP routes, undermining reproducibility. | Migration `0002_snapshot_guards` adds PostgreSQL UPDATE/DELETE/TRUNCATE guards on all five snapshot tables. Historical records are not rewritten. `test_snapshot_data_cannot_be_rewritten` covers all tables and operations and checks SQLSTATE 55000, so an incidental foreign-key error cannot make the test pass. Privileged database owners can still alter the schema. |
| R10 | **Medium** | Add a third computer, clear only the second computer's RAM-process lower bound, then remove the third computer. Its remaining upper bound disappeared because every editor remounted. | Stable computer identities preserve unaffected draft editors across deletion; loading examples still resets them intentionally. Frontend `keeps partial range drafts when another computer is removed`. |
| R11 | **Low** | An empty required label on computer 2 prevented “Estimate first computer,” despite computer 2 not being part of the request. | Apply native validation to the shared model/workload and only the computers used by the action. Frontend `can estimate the first computer while another computer has an incomplete label`. |
| R12 | **Medium** | A malformed HTTP 200 response was cast to a prediction and could crash rendering. Requests could stall indefinitely. Generic proxy errors claimed no result was saved even though persistence could have completed. | Validate the UI response contract before rendering, bound requests to 15 seconds, reject unsubstantiated measured/calibrated labels in this MVP, and verify comparison workloads/model snapshots agree. Preserve unknown save status on unconfirmed responses; no automatic retry. Frontend malformed-body, evidence, differing-workload, timeout, and existing offline/422 tests. |
| R13 | **Low** | `formatBytes(1)` displayed `0 GiB`; the “exact byte counts” disclosure contained only inputs, not computed output ranges. Small nonzero allocations and close boundaries were difficult to inspect. | Display small signed/nonzero quantities in bytes and include the complete result in the exact JSON view. Frontend `shows small nonzero and negative byte counts without rounding to zero`. |
| R14 | **Medium** | CI built production assets but ran browser tests against `next dev`, leaving the production server/proxy behavior untested. Local tests could silently reuse an unrelated running server. | CI browser tests now use `npm start` after the build, and server reuse is disabled. Reproduce with `npm run build`, migrations, and `CI=1 npm run test:e2e`; the browser flow passed against production. |
| R15 | **Low** | The baseline suite emitted a Starlette deprecation warning for its httpx TestClient adapter. | Replace the test-only httpx dependency with the supported httpx2 adapter and lock its dependency graph. The full suite passes without that warning. |
| R16 | **Low** | CPU placement changed the reported GPU capacity to zero even when the hardware profile declared 12 GiB of usable VRAM, conflating allocation and device capacity. | Preserve the declared capacity independently of allocation and mark unused budgets explicitly. `test_cpu_placement_preserves_the_declared_gpu_capacity`. |
| R17 | **High** | The API accepts up to 1,024 analytical slots, but pinned llama.cpp defines `LLAMA_MAX_SEQ = 256` and rejects larger `n_seq_max`. A small-cache configuration with 257 slots could fit memory and still receive support. | Preserve generic analytical inputs but flag more than 256 slots as unsupported for that exact runtime revision. `test_pinned_runtime_sequence_limit_is_not_confused_with_memory_fit` checks 256 versus 257 with both memory budgets fitting. |

The baseline security cases were also executed against the original `main.py` loaded from Git, using a temporary PostgreSQL schema and synthetic requests: rebound Host/Origin POST **200**, NaN JSON **500**, nested JSON **500**. The temporary schema was removed. No production records or real benchmark data were involved.

### Run the regressions

After the README setup, create/use a database whose name ends in `_test`:

```bash
export TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lab_test
uv run pytest -q tests/test_review_regressions.py tests/api/test_api_review.py
npm test
```

Individual cases can be selected by the table's test name with `uv run pytest -q -k NAME` or `npm test --workspace apps/web -- -t 'test title'`. API tests use isolated temporary schemas. The complete test run also verifies existing behavior, not just the new cases.

## Mathematical and scientific assessment

For constant-head, full transformer attention with equal K/V dimensions and dtypes:

```text
baseline KV bytes = 2 × layers × per-request context × KV heads × head dimension
                    × scalar bytes × concurrent slots
```

The factor of two represents K and V. MHA, GQA, and MQA differ in KV-head count, not in an arbitrary extra multiplier. Attention heads optionally validate the grouping ratio; query heads do not replace KV heads in the formula. The raw formula was correct in the original implementation. The defect was using that raw baseline as an allocation budget for a runtime with known padding.

Pinned llama.cpp source evidence:

- [`llama-cparams.h`, line 8](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-cparams.h#L8) and [`llama-context.cpp`, lines 192–195](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-context.cpp#L192): the pinned runtime limits concurrent sequence slots to 256.

- [`llama-context.cpp`, lines 386–401](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-context.cpp#L386): context is padded to 256 tokens; separate streams also pad per-sequence context.
- [`llama-kv-cache.cpp`, lines 208–233](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-kv-cache.cpp#L208): KV tensor sizes and placement derive from model layer devices and KV dimensions.

Version 0.1.1 rounds combined context to 256-token units for the allocation lower bound and each slot separately for its upper bound. This covers the modeled unified and per-slot layouts without treating a conservative upper bound as a definite failure. `test_unknown_cache_layout_does_not_make_upper_bound_a_definite_failure` checks the range-crossing case; `kv_cache_bytes` is explicitly the upper bound, not a measurement. It is not a measurement of total backend memory, does not model prefix sharing, and is not a claim that all buffer/tensor alignment overhead is covered. Unmodeled runtime versions remain explicitly unknown and expose a baseline-only policy.

Other reviewed calculations behaved as specified:

- GPU/CPU weight components conserve supplied artifact bytes across placements. GPU KV and CPU KV are separate placements; RAM and VRAM capacities are never pooled to claim fit.
- Artifact bytes drive weight storage. Q4 versus Q8 tests use supplied sizes rather than assuming an exact size ratio. MoE active parameters never reduce stored weights.
- Buffer/reservation ranges and explicit headroom are added independently. Upper-bound fit, lower-bound failure, crossing ranges, negative remaining capacity, and zero explicit headroom are exercised.
- Missing metadata or overheads remain unknown; no default parameter-to-weight conversion or overhead policy fills the gaps. Known components remain visible when a total cannot be completed.
- Runtime rules cite a pinned upstream revision. They remain narrow documented capability rules, not execution verification or validation of arbitrary model artifacts, drivers, CUDA toolkits, or CPU instruction support.

## Coverage against the three blueprint documents

| Review area | Assessment after fixes |
| --- | --- |
| VRAM/RAM equations and units | Independent byte budgets with explicit components, headroom, intervals, and known padding; loading/staging overhead remains supplied input. |
| MHA/GQA/MQA and context scaling | Raw baseline, rounded allocation, dtype scaling, concurrency, aligned context doubling, and boundary cases tested. |
| Quantization/model storage | Actual artifact bytes retained; no params-times-bits shortcut or MoE active-weight reduction. |
| CPU/GPU offload | Weight conservation and independent KV placement tested; arbitrary byte splits stay operationally unknown. |
| Compatibility | Missing metadata separated from incompatible metadata; unsupported devices/layouts/runtimes flagged rather than silently mapped to known hardware. |
| Edge cases/uncertainty | Bounds, NUL, invalid JSON, missing metadata, range overlap, zero headroom, and unknowns tested. Analytical evidence remains experimental. |
| API/storage/security | Typed endpoints, shared comparison inputs, atomic transactions, schema checks, append-only snapshots, local HTTP boundaries, generic storage errors. No benchmark-ingestion surface. |
| Frontend | Relevant-field validation, stable drafts, runtime response checks, errors/timeouts, exact output view, and mobile layout verified. |
| Tests/CI | Original tests plus new regressions; production browser testing and generated-type/fixture drift checks. Independent package tests remain possible without FastAPI/PostgreSQL. |
| Reproducibility/privacy | Input snapshots, model/runtime revisions, sources, estimator version and allocation policy preserved. Telemetry remains off; no prompts, serial numbers, artifact paths, automatic upload, or empirical claims added. |

## Validation and remaining limitations

Local verification after fixes: **109 Python tests**, **14 frontend tests**, and **1 production Chromium flow** passed. TypeScript, production build, Ruff lint/format, and generated API-type checks passed. A fresh isolated estimator/catalog installation passed **68 tests** without FastAPI or a database. To avoid reusing local wheel caches during review, the isolated command used `uv run --no-cache --isolated --no-project --with ./packages/simulation --with ./packages/catalog --with pytest pytest -q tests/test_estimator.py tests/test_review_regressions.py`. CI independently runs the PostgreSQL and web suites on the updated branch.

`npm audit --omit=dev` and `pip-audit` were used to check third-party dependencies against available advisory data. No known vulnerabilities were reported for audited third-party packages at review time; the three local `lahl-*` packages are not indexed on PyPI and were reviewed from source. Advisory checks are not proof of absence of security defects.

Remaining limitations are explicit MVP boundaries:

- No independent memory or performance measurements, calibration, held-out validation, throughput/latency predictions, or accuracy claims. Software tests do not replace those studies.
- Artifact file bytes are a proxy for resident stored weights. Repacking, retained host copies, memory mapping, loading peaks, process/compute buffers, and additional allocator alignment must be covered by supplied ranges. A claimed upper range is not statistically validated.
- The initial compatibility rule covers only a narrow Linux x86_64 / llama.cpp v0.8.0 / Llama GGUF / CPU or dedicated Ampere/Ada subset. It does not inspect a real artifact or probe an actual driver/build/device.
- No tensor-level offload mapping, shared/unified memory model, multi-GPU/eGPU, SSD offload, quantized KV blocks, unequal K/V dimensions, hybrid/recurrent/sliding-window/MLA attention, or model context-quality validation.
- No public hosting/authentication, prediction-history UI, request idempotency, benchmark agent/ingestion, or tamper-proof storage. A timed-out request may have been saved; the UI reports uncertainty and does not retry automatically. A privileged DBA can change database guards.

The fixes remove the identified blockers for an **experimental, assumption-based analytical MVP**. Merge readiness still requires the updated branch's CI to pass and human approval. This review does not justify releasing a scientifically validated hardware predictor or changing either PR's merge state. PR #2 continues to target the blueprint branch; integrating into main requires the maintainer's intended blueprint/implementation sequence.
