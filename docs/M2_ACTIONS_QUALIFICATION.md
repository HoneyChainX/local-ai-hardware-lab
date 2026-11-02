# Opt-in M2 qualification on GitHub Actions

**Prepared for review; no empirical workflow has been dispatched.** This path is for maintainers without a local Linux machine. It does not run a model on pushes, pull requests, schedules, successful CI, or completion of another workflow. The normal M1/M2 CLI, its terminal consent, and its disabled uploader are unchanged.

**M2.1 update:** observations are still discarded by default. A separate explicit scope can retain one sanitized private summary for one day. See the [evidence contract, consent, retention and limitations](M2_1_PRIVATE_EVIDENCE.md); no raw report/log or public publication is authorized.

## Authorization: two manual actions, one fixed run

Interactive `RUN` consent cannot be represented safely by a GitHub-hosted job. This implementation does **not** pipe text into the CLI, create a pseudo-terminal, add `--yes`, or infer consent from environment variables. It provides a separate, narrowly scoped trusted qualification UI:

1. After reviewing and approving this PR, a maintainer may separately merge it and explicitly enable the repository Actions variable `M2_QUALIFICATION_ENABLED=true`. This preparation does neither. The absent/false variable leaves both manual jobs disabled.
2. Review the exact current `main` source commit and [fixed plan](../tools/qualification/plan.json). Manually dispatch **Authorize one M2 qualification** on `main`, entering its full 40-character SHA, the canonical plan digest below, `APPROVE_ONE_M2_CPU_QUALIFICATION`, and an affirmative billing checkbox (default **false**).
3. The authorization workflow checks GitHub's server-side run provenance, current main SHA, allowlisted actor ID, current admin/maintain repository role, first attempt, exact inputs, and repository identity. The initial allowlist is owner **HoneyChainX**; changing it requires a reviewed code change. Bots, forks, other branches, automatic events, debug mode, reruns, changed plans, and missing acknowledgments fail closed.
4. It issues a **one-hour**, one-run authorization artifact containing only source/plan digests, approving GitHub identity, run ID, validity times and the selected retention mode. It acquires/builds/runs no runtime or model. This tiny **authorization metadata** artifact has one-day retention; it contains no benchmark report, performance values, hardware metadata, prompts, paths, logs, or credentials.
5. A second deliberate dispatch of **M2 empirical qualification (manual only)** requires that authorization run ID and `EXECUTE_APPROVED_ONE_M2_RUN`. There is no `workflow_run` chain or programmatic dispatch. Only an allowlisted maintainer can consume it.
6. Execution checks the successful authorization workflow's immutable source/provenance, artifact SHA-256 and bounded JSON shape, current permissions/main, scope, expiry, and earlier consumer history. Workflow-wide concurrency serializes consumers. **Any earlier execution attempt with that authorization ID consumes it**, including failed/cancelled attempts; reruns are refused. A new attempt needs a new authorization. History beyond the bounded inspection window also fails closed.

Both dispatches default `retain_summary=false`. To retain evidence instead, the authorizer must explicitly select true and type `RETAIN_ONE_DAY_PRIVATE_SANITIZED_SUMMARY`; the executor must explicitly select true again. Modes must match. Live private repository checks run before authorization, execution and staging. This optional private artifact is not public sharing, community submission or an agent upload grant. See the M2.1 guide before selecting it.

Canonical plan SHA-256 (JSON sorted keys, compact UTF-8; not the pretty file's raw digest):

```text
32d4920143a9cf40e41eebd9d2aba3df66182ace5db0df1c8427dc012faf6e7c
```

`python3 -m tools.qualification plan` computes it without downloading or executing anything. The plan binds the upstream source, model/license/revision/content hash, CPU build flags, agent/profile/workload, resource limits, disabled uploads, and retention. The source commit additionally binds the workflows and all implementation code. A new main commit invalidates an old grant, even if the plan has not changed.

The approval explicitly delegates one build from the reviewed pinned source/recipe and one three-trial measurement set on the verified public artifact. After building, the executor revalidates the server-side approval, freezes root-owned read-only files and a build digest receipt, and creates the actual private file/stat specification. A one-use in-memory `OneUseRun` capability binds that exact specification before calling the **existing** controller approval API. A changed file/spec/limit or second call is refused. This is a separate trusted UI authorization contract, not a claim that an interactive user typed `RUN` or approved arbitrary local files. Arbitrary same-process Python, repository administrators changing trusted code, or compromised maintainer credentials remain outside that boundary.

GitHub environment required-reviewer controls are [plan-restricted for private repositories](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments). This design does not silently depend on an unprotected/auto-created environment, require making this repository public, or assume an Enterprise subscription. It uses explicit authenticated maintainer dispatches and read-only GitHub provenance checks. API permission/availability failures deny execution; they do not weaken approval. The enable variable alone is never sufficient authorization.

## Official model and trusted source

Metadata was verified on 2026-10-31 using the official Hub repository, its immutable API metadata, its model card/license, and its raw Git LFS pointer. Only metadata/text was retrieved during preparation; **no model weights or llama.cpp executable were downloaded or executed**.

| Property | Reviewed value |
| --- | --- |
| Publisher/repository | [Qwen/Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) |
| Exact official filename | `qwen2.5-0.5b-instruct-q4_k_m.gguf` (lowercase filename) |
| Immutable revision | `9217f5db79a29953eb74d5343926648285ec7e67` |
| Content size | `491400032` bytes |
| GGUF SHA-256 / official LFS OID | `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |
| License | [Apache-2.0, Copyright 2024 Alibaba Cloud](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/LICENSE) |
| License file SHA-256 | `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e` |
| Model-card SHA-256 | `fa1fede7f775a20f111cc098c00900092020572ce78976970a5b0ad9ca211999` |
| Upstream llama.cpp source | [`8642541b255bfb5dc39cd351a178be09013a55d6`](https://github.com/ggml-org/llama.cpp/tree/8642541b255bfb5dc39cd351a178be09013a55d6) |

The acquisition component under `tools/qualification` is **outside the standalone agent**. It checks public/non-gated status, exact repository revision/filename/license, metadata size/LFS digest, model-card/license bytes, and exact LFS pointer before streaming a bounded download. It validates final byte count, full content SHA-256, and GGUF magic, then rechecks the model digest before execution. HTTP is refused, redirects are restricted to official HF/CDN hosts, no credentials are sent, and partial downloads are deleted. A mismatch cannot fall back to another filename, quantization, revision, publisher, or model.

The executor fetches only the pinned upstream Git commit, verifies HEAD and clean tracked files, configures the reviewed CPU-only CMake recipe, and builds only the `llama-server` target locally. Shared libraries, host-native CPU tuning, OpenMP, GPU backends, prebuilt UI assets, llama-connect downloads, and OpenSSL are disabled. The build's configured cache and binary digest are checked; no downloaded llama.cpp binary or unreviewed runtime version is used. Build and measurement have no external network access. Python dependencies come from the frozen workspace lockfile; ordinary upstream toolchain/runner-image trust remains necessary.

## Runtime, storage, memory and billing limits

Both manual workflows use **`ubuntu-24.04`**. They have read-only contents/Actions permissions and immutable action commit pins. They cannot dispatch another workflow or write the estimator database. There is one job per workflow, no matrix, no automatic retry and no benchmark cache. Only the explicitly approved M2.1 scope can transfer a private sanitized artifact.

| Boundary | Configured limit |
| --- | --- |
| Authorization job | 2 minutes; no runtime/model acquisition or execution |
| Execution job | 30 minutes total, including preparation and teardown |
| Persistent job scratch data | Dedicated 3 GiB ext4 loop filesystem for model/source/build/venv/work |
| Private temporary files | `/tmp` 64 MiB and `/var/tmp` 16 MiB tmpfs caps, also charged to the service memory limit; compiler TMPDIR uses bounded scratch |
| Acquisition scope | 240 seconds; exact model size; 180-second streaming deadline; no download retry/resume |
| Build scope | 600 seconds, 4 GiB memory, no swap, 200% CPU quota, two compiler jobs, 256 tasks |
| Measurement scope | 660 seconds, 3 GiB memory, no swap, 100% CPU quota, 128 tasks |
| M2 plan | Three fresh processes; one thread; context 4096, input 512, output 128, batch 512, microbatch 128, one slot, CPU f16 KV, no fit/warmup/cache/speculation |
| Agent deadlines | Startup 90 s, request 90 s, session 600 s; graceful shutdown 5 s plus bounded reaping 3 s |

The measurement service runs as unprivileged UID/GID 65534, distinct from the Actions runner. Its network namespace contains only loopback; root-owned input files and source/venv are read-only, environment/credentials are stripped, privilege escalation/core dumps are disabled, and cgroup OOM handling terminates the scope. Process-group cleanup remains in M2, with the systemd control group as an additional outer lifetime/memory/CPU limit. Teardown stops all scopes, unmounts/deletes scratch and deletes local authorization metadata, including on failure. A lost VM or forced Actions cancellation can prevent final cleanup steps; GitHub-hosted VM disposal is the last boundary. Framework/toolcache/repository overhead is outside the scratch cap.

This private repository's standard Linux runner usage draws from the account's included minutes and can incur overage. [GitHub's pricing page](https://docs.github.com/en/billing/reference/actions-runner-pricing), checked 2026-10-31, lists **$0.006/minute** for standard 2-core x64 Linux and rounds each job to whole minutes. The configured 2 + 30 minutes would be approximately **$0.192 for 32 billable minutes**, before included usage, tax, pricing changes, or platform cancellation/cleanup behavior. This is a planning estimate, **not an invoice/spend guarantee**. Authorization metadata storage is tiny and retained one day; model/build/report caches are not uploaded. Ordinary PR CI also consumes its normal minutes. A maintainer must review the account's current plan, included usage, budgets/spending controls and Actions availability before enabling the workflows; no billing settings are changed here.

## What a future approved run checks—and what it does not prove

The worker validates Ubuntu 24.04/x86_64, CPU affinity availability, page size, monotonic clock resolution, actual cgroup memory/swap/CPU/task caps, and loopback-only networking **before** executing the runtime. Environment values remain in memory by default; optional M2.1 retention includes only its closed numeric/enum subset. Hostnames, serials, hardware IDs, exact product strings, personal paths and environment dumps are not collected/exported.

For all three real trials it checks native processed/generated/cache/decode counters, observed settings, throughput methods, token-event TTFT, startup timing, root RSS sampling windows/gaps/flags, and normal owned-process cleanup. It requires explicit unknown native model-load timing and unobserved effective batch/offload fields; it does not relabel startup as weight-load time, device totals as process memory, or sampled maxima as true peaks. Fixture/test-only reports cannot pass the real-observation gate. Existing deterministic CI separately covers cancellation, hard deadlines and parent-death cleanup with controlled processes; the real workflow does not authorize extra negative benchmark runs beyond the fixed three-trial set.

**No raw report/log, binary, model file or identifying environment dump is retained or published.** Discard-only mode checks observations/uncertainty in memory and discards them. Optional M2.1 scope retains a bounded, separately approved sanitized private summary for one day; it never publishes it. Console output remains constant status markers; runtime/build output goes to the null device. No agent upload client, calibration write, database ingestion, public release, or repository visibility change is introduced. GitHub still retains ordinary workflow/actor/audit metadata and infrastructure logs separately from measurement data.

A successful discard-only run is an ephemeral **functional empirical smoke check**; discarding observations prevents later numerical audit. Optional M2.1 summaries enable a limited private numerical audit, without independent instrument-accuracy verification. Shared virtual CPUs, runner-image/compiler updates, quotas, sampling overhead/gaps, unknown cache/thermal state, partial effective settings, a single small Qwen model, and unavailable native model-load timing limit scientific conclusions. The build is source/model/recipe pinned, not a byte-identical hermetic toolchain. No accelerator, other model family, local purchasing prediction, or estimator accuracy is qualified by it. Publication, calibration or expanded scope needs separately reviewed authorization.

## Test status and readiness

See [verification](M2_ACTIONS_QUALIFICATION_VERIFICATION.md). Offline tests use mocked GitHub/HTTP/artifact data and explicitly test-only observations; they acquire/build/execute no real model. Ordinary CI includes a **synthetic** Ubuntu 24.04 probe of the same filesystem/cgroup/network restrictions using Python only. It does not import/run a measurement adapter or acquire a model/runtime.

Before the first real attempt: approve/merge the reviewed PR separately, confirm the account's billing/API prerequisites, enable the repository variable, and perform both manual authorizations against the exact current main SHA and plan digest. Both manual workflows, the real upstream build/model acquisition, and empirical qualification remain **unexecuted** until that approval. A first attempt can fail closed because of API availability, image/toolchain drift, build/resource limits or a genuine measurement mismatch; those failures must be reviewed without silently relaxing the plan or fabricating results.
