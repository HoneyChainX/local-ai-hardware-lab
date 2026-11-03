# M2.2 — final cloud benchmark preflight audit

Audit date: **2026-11-03 UTC**. Audited main: [`02674808fa87e6b9a6e102cd73883df493df2710`](https://github.com/HoneyChainX/local-ai-hardware-lab/commit/02674808fa87e6b9a6e102cd73883df493df2710), merging [PR #8](https://github.com/HoneyChainX/local-ai-hardware-lab/pull/8). Recommendation: **NO-GO for first execution** until the evidence defect below is reviewed/resolved and the owner confirms Actions configuration and financial capacity.

The assessment used GET APIs, source/schema inspection, official model metadata/license/LFS pointer text, and synthetic tests. No qualification variable, permissions, billing or visibility settings were changed. Neither manual workflow was dispatched; their API histories both contained zero runs. No model weights or benchmark executable was downloaded, built or executed. The separate fix proposal does not change main or any settings; ordinary PR CI is distinct from qualification and may consume its usual account usage.

## Repository and operational readiness

| Critical check | Status | Evidence / finding |
| --- | --- | --- |
| PR #8 merged correctly | PASS | GitHub reports merged; its head `c86ca5e` is an ancestor of main and the merge tree is identical to that head |
| Four CI jobs on latest main | PASS | [Run 41529608122](https://github.com/HoneyChainX/local-ai-hardware-lab/actions/runs/41529608122): `python`, `offline-agent`, `web`, `qualification-contract` all succeeded |
| Actions operational | PASS | Recent main push completed on hosted runners; this proves recent operation, not current account balance or complete administrative policy |
| Workflow registration / manual-only configuration | PASS | GET workflows: both qualification workflows `active`; both files on default `main` declare only `workflow_dispatch` |
| Actual Actions enabled/allowed-actions policy | NOT VERIFIED | GET repository `/actions/permissions` returned HTTP 403; current administrative configuration cannot be asserted |
| Actual `M2_QUALIFICATION_ENABLED` value | NOT VERIFIED | GET `/actions/variables/M2_QUALIFICATION_ENABLED` returned HTTP 403. Unknown, not assumed absent/false. Source requires literal `true` |
| Default repository workflow permissions | NOT VERIFIED | GET `/actions/permissions/workflow` returned HTTP 403. Both manual workflow files explicitly request only `contents: read`, `actions: read` |
| Maintainer eligibility | PASS | GET collaborator permission confirms `HoneyChainX` is admin; this matches the reviewed allowlist. It does not grant this audit permission to dispatch |
| Actual dispatch/account eligibility | NOT VERIFIED | Static prerequisites and admin role are present; no dispatch was attempted. Action allowlist, variable, billing, limits and actual job-token API behavior still require confirmation |
| Owner plan / included / remaining usage | NOT VERIFIED | `/user` returned login but no plan. Both legacy Actions billing and current user usage GETs returned HTTP 403. No available balance can be calculated |
| Budget / spending stop / payment status | NOT VERIFIED | No accessible personal-account budget information; the attempted personal budget route returned 404, which does not prove no budget. Owner type is `User`; organizational budget APIs do not establish this owner's capacity |
| Current account can fund this workflow | NOT VERIFIED | Passing CI is not billing approval or proof of remaining included usage/payment capacity |

Read-only endpoint results above are permission/availability observations, not instructions to widen a token. The connector rejects some settings endpoints as unsupported; the configured CLI's GET fallback produced the HTTP results recorded here. No credential value was inspected or exposed.

## Technical, privacy and evidence gates

| Critical check | Status | Evidence / finding |
| --- | --- | --- |
| llama.cpp pin | PASS | Upstream commit API and [pinned CMake source](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/CMakeLists.txt) confirm `8642541b255bfb5dc39cd351a178be09013a55d6`, version 0.8.0 (source default identifies development build) |
| Official GGUF metadata / license | PASS | Live official immutable revision API, license, README and raw LFS pointer agree with all [plan](../tools/qualification/plan.json) pins; public/non-gated, Apache-2.0. Only metadata/text was read |
| Downloaded model content verification | NOT VERIFIED | No weights downloaded. Full content hash, byte count and GGUF magic are mandatory gates during the later approved acquisition |
| Ubuntu 24.04 and sandbox primitives | PASS | Main CI's synthetic Ubuntu probe exercised the actual cgroup, loop filesystem, read-only mounts, unprivileged UID, private loopback and secure-reader boundaries; no agent/model executed |
| Python / uv / system tools | PASS | Workflows pin uv 0.12.23 and use `/usr/bin/python3` with `--no-managed-python`, frozen non-editable wheels. Package floor is Python 3.12; [published Ubuntu manifest](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md) lists Python 3.12.3, GCC/G++, make, CMake and Git. The image remains mutable |
| Build recipe / dependencies | WARNING | Pinned options exist upstream; CPU-only/server target, Release, UI/prebuilt downloads/connect/OpenSSL/subprocess/GPU/OpenMP off. CMake >=3.14, C++17 and pthreads required. Compilation and its 3 GiB disk/4 GiB memory/10-minute fit remain untested |
| CPU instruction requirements | WARNING | `GGML_NATIVE=OFF` still defaults to AVX/AVX2/BMI2/FMA/F16C/SSE4.2 at this pin. `x86_64` alone does not prove these features; unexpected hosted CPUs can fail. No raw hardware identifiers need be collected |
| Optional compiler cache | WARNING | Upstream defaults `GGML_CCACHE=ON` and can auto-select ccache/sccache. Current published image does not list them, but future image drift could encounter read-only home/cache permissions. A later recipe hardening can explicitly disable it; no unreviewed plan change here |
| Network requirements | WARNING | Metadata GET using qualification's no-redirect client passed here. Approved acquisition still needs HTTPS/DNS to GitHub/HF and allowed HF CDNs; authorization artifacts need GitHub's permitted signed CDN. Build/run external network remains disabled. Actual weight/CDN transfer and workflow-token permissions are untested |
| Limits and deadlines | PASS | Authorization 2 min; execution 30 min. Scratch 3 GiB plus small bounded evidence staging; acquisition 240 s, build 600 s/2 CPU/4 GiB, run 660 s/1 CPU/3 GiB, swap zero, bounded tasks. Agent startup/request 90 s, session 600 s, shutdown 5 s/reap 3 s |
| Cleanup / failure behavior | WARNING | Guardian deadlines/process-group cleanup have controlled-process tests; synthetic outer sandbox passed. Real binary cleanup/OOM and full acquisition/build/run lifecycle remain unverified. Always-run teardown can be interrupted by job/VM failure; VM disposal is the last boundary |
| One-use authorization / replay | PASS | Source/plan/ref/repository/maintainer/server provenance bound; one hour, first attempts only; serialized execution and any earlier consumer attempt burns the grant; no CLI consent bypass or automatic retry |
| M1/M2/schema compatibility | PASS | M1/M2 files unchanged by PR #8; generated M2/M2.1 wire schemas match source. Proposed fix changes semantic validation only, not schema/version or workload |
| Actual producer → M2.1 summary counters | BLOCKER | **High:** optional retention rejects legitimate M2 phase-specific counters; see reproduction and proposed fix below. Discard mode does not invoke this summary gate |
| Scientific metric rules | PASS | Existing count/rate/unit/clock/sampling checks, generation's `predicted_n - 1`, null native load, CPU GPU-not-applicable and unverified/ineligible labels remain. No empirical accuracy is established |
| Default discard / separate evidence consent | PASS | False-by-default retention inputs, separate exact phrase, matching second dispatch and live private-repository checks. No summary staging in discard mode |
| Private artifact contents and retention | PASS | Closed allowlist; one exact JSON path <=64 KiB, 0600 file/0700 staging, one-day retention. No prompts/completions/token IDs, paths, secrets, raw logs, models, hostnames or hardware identifiers. Aggregate counts are arithmetic inputs, not token content |
| Retention deletion / privacy limits | WARNING | One day is the configured platform retention, not a recall guarantee. Repository readers can copy artifacts; later visibility changes can expose copies. Logs/actor/audit metadata are GitHub infrastructure metadata, separate from the summary. Delete artifacts before any future visibility change |
| Agent uploads / dataset / calibration | PASS | Agent uploader stays disabled; no ingestion/calibration path or automatic publication. The tooling's separately consented private artifact is not a community upload grant |
| Empirical/platform qualification | NOT VERIFIED | No real counters, model load, performance, acquisition, compilation or optional artifact delivery have been qualified. Shared virtual CPUs, sampled RSS, transport buffering, cold-cache uncertainty and partial effective settings limit conclusions |

Exact reviewed public model:

- `Qwen/Qwen2.5-0.5B-Instruct-GGUF`, `qwen2.5-0.5b-instruct-q4_k_m.gguf`.
- Revision `9217f5db79a29953eb74d5343926648285ec7e67`; size **491400032 bytes**.
- SHA-256 / official LFS OID `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
- License file hash `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`; README hash `fa1fede7f775a20f111cc098c00900092020572ce78976970a5b0ad9ca211999`.
- [Official immutable metadata](https://huggingface.co/api/models/Qwen/Qwen2.5-0.5B-Instruct-GGUF/revision/9217f5db79a29953eb74d5343926648285ec7e67?blobs=true), [license](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/LICENSE). This is metadata verification, not a claim to have hashed downloaded weights.

## Confirmed defect and isolated proposal

M2 `rates()` emits prompt counters without generation duration, generation counters without prompt duration, and neither includes derived decode steps. `snapshot_counters()` supplies the complete trial snapshot. M2.1 compared whole objects, so every real producer-shaped summary would fail after spending the benchmark's time. Existing fixtures supplied complete snapshots for every metric and missed the mismatch.

The separate proposal compares **every counter actually supplied by the metric** with its trial snapshot. Existing metric validators still require the phase's actual count/duration, zero cache reuse and correct rate arithmetic. No missing field is fabricated or copied from another phase. Counter disagreements, fixture provenance, privacy and uncertainty checks still fail closed.

The new regression invokes the actual M2 parser on explicitly synthetic native JSON, changes its observation source to `test_double` before summary handling, and retains the `simulated_fixture`/`unverified` labels. It failed on audited main with `invalid_qualification_summary`, then passed with the proposed fix. Two additional regressions reject prompt/decode duration disagreements. Reproduce without a model or process:

```bash
uv run --no-sync pytest -q tools/qualification/tests/test_evidence.py -k 'producer_phase or phase_specific_counter'
uv run --no-sync pytest -q agents/benchmark/tests packages/benchmark_schema/tests tools/qualification/tests
```

Local result: **401 passed**, Ruff lint/format and unchanged wire-schema checks passed. Main's complete database/browser/standalone/sandbox evidence remains the successful run linked above; the fix PR's ordinary CI reports its own complete-suite result. No manual workflow is needed for these tests.

## Financial assessment

The current [published standard private Linux 2-core rate](https://docs.github.com/en/billing/reference/actions-runner-pricing) is **$0.006 per runner-minute**, rounded per job. Execution alone has a 30-minute configured envelope: **$0.180**. One authorization plus one execution has **2 + 30 = 32 runner-minutes**, approximately **$0.192 compute** before included usage, storage, tax and platform cancellation/cleanup behavior. There is no measured runtime baseline, so this is a planning allowance, not an invoice or guaranteed spend cap.

The owner may pay zero incremental compute if sufficient included usage remains. GitHub now documents included compute as a shared monetary allowance rather than a fixed minute balance. **The actual plan, allowance, consumed/remaining usage, payment method, budgets and stop-at-budget behavior are unavailable to this audit. Financial readiness is NOT VERIFIED.** See the owner's [usage](https://github.com/settings/billing/usage), [budgets](https://github.com/settings/billing/budgets) and [billing summary](https://github.com/settings/billing/summary).

Additional exposure: ordinary PR CI, failed attempts, fresh authorizations, deliberate repeated dispatches, other repositories drawing from the same allowance, and artifact storage (small authorization ZIP plus optional <=64 KiB summary and archive overhead for one day). Stored copies and platform accounting can outlive local cleanup. There is no account-wide spending cap in this code. Consult [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions); no billing setting was modified.

## Required maintainer decisions before the first execution

1. Review and resolve the isolated counter fix, explicitly approving any merge; confirm all four CI jobs on the resulting main. This audit does not merge it. Review the remaining first-run risks; a safe failure is still possible.
2. In the owner's UI, verify Actions and pinned actions are permitted, manual dispatch is available, and inspect the **actual** enable variable/default permissions. Separately confirm enough included compute or a suitable funded budget/payment method, the applicable spending-stop behavior, and accept the per-attempt compute/storage exposure. Keep the enable variable off until the maintainer explicitly approves enablement.
3. Review the exact **then-current** main SHA and canonical plan. Audited plan digest: `32d4920143a9cf40e41eebd9d2aba3df66182ace5db0df1c8427dc012faf6e7c` (`python3 -m tools.qualification plan`). The proposed validator fix does not change this plan, but its eventual merge changes the source SHA and requires fresh approval. Do not reuse this audit's old main SHA after a merge.
4. Decide **discard** or **one-day private sanitized evidence**. For scientifically auditable first-run values, explicitly approve private retention after reviewing reader access, exclusions, deletion and copying/visibility risks. This is not public publication or calibration permission.
5. Only after those decisions, the maintainer—not this audit—may separately approve enablement and the two manual dispatches below. No approval, billing capacity or enablement is inferred from this report.

| Exact workflow | Mandatory authorization prerequisites |
| --- | --- |
| **Authorize one M2 qualification** (`m2-qualification-authorize.yml`) | `main`, enable variable explicitly approved/set to literal `true`, allowlisted `HoneyChainX` identity/current admin role; exact current `source_sha`, canonical `plan_sha256`, `approval=APPROVE_ONE_M2_CPU_QUALIFICATION`, `acknowledge_billing=true`. Default `retain_summary=false`/blank phrase; optional retention additionally requires `retain_summary=true` and `summary_approval=RETAIN_ONE_DAY_PRIVATE_SANITIZED_SUMMARY` |
| **M2 empirical qualification (manual only)** (`m2-qualification.yml`) | Successful unused authorization run ID, same current source/plan, first attempt within one hour, `confirmation=EXECUTE_APPROVED_ONE_M2_RUN`, retention choice matching authorization, private repository for retention. Any earlier consumer attempt requires a fresh grant |

**Final decision: NO-GO today.** A reviewed fix plus owner verification and explicit financial/execution/retention decisions are prerequisites, not automatic authorization. No benchmark, setting change, artifact publication, release, merge or visibility change is part of this audit.
