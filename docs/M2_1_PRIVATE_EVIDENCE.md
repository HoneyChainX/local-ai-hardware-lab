# M2.1 — privacy-safe empirical qualification evidence

Status: **implemented for review; real acquisition, compilation and empirical execution remain pending.** This change contains no benchmark observations. Automated inputs are synthetic test fixtures, never empirical evidence. It does not enable qualification, dispatch a run, publish a release, change visibility or qualify a platform.

## Consent and default behavior

Both manual workflows still require `M2_QUALIFICATION_ENABLED=true`, current reviewed main/source and plan digests, an allowlisted maintainer's verified identity and current admin/maintain role, explicit execution approval and billing acknowledgment. The variable remains absent/false by default. No push, PR, scheduled or workflow-completion event runs a model. The normal local CLI's terminal consent, one-use controller capability, private file binding and disabled agent uploader are unchanged.

The [existing two-dispatch procedure](M2_ACTIONS_QUALIFICATION.md) now has two possible retention scopes:

| Scope | Authorization dispatch | Execution dispatch | Result |
| --- | --- | --- | --- |
| Default, discard | `retain_summary=false`; leave `summary_approval` blank | `retain_summary=false` | Same checks and measurements; constant status only; observations discarded |
| Optional private evidence | Deliberately set `retain_summary=true` **and** type `RETAIN_ONE_DAY_PRIVATE_SANITIZED_SUMMARY` | Deliberately set `retain_summary=true` again | At most one bounded sanitized JSON artifact in this private repository, retained one day |

Retention is separate from `APPROVE_ONE_M2_CPU_QUALIFICATION`, `acknowledge_billing=true` and `EXECUTE_APPROVED_ONE_M2_RUN`. The default retention checkboxes are false. The closed grant binds the selected retention mode to the reviewed source/plan, approving actor and authorization run. It still expires after one hour; any earlier execution attempt consumes it, including failed/cancelled attempts. No automatic retry or resume is added. M2.1 changes the plan/grant format; old grants are refused and require fresh approval, never upgraded to retention consent.

The server's repository identity and **private visibility** are checked when retention is authorized, immediately before execution and again after measurement before staging. Unknown/public/internal visibility, changed main/plan, expired approval, permission failure, provenance failure or a retention mismatch fails closed. The upload step additionally requires successful staging's constant `evidence_ready=true`, the affirmative execution input and a private repository event. No summary is staged in discard mode.

This is a narrowly scoped **qualification retention authorization** for a reviewed, fixed schema and destination before values exist. It is not an M5/community upload grant or permission to publish. It does not implement or relax M5's future exact-byte preview and per-payload approval. Keeping it outside the agent preserves the agent's no-upload boundary. Operators must understand that selecting private retention deliberately transfers sanitized values from the isolated worker to GitHub Actions artifact storage.

## Data contract and scientific checks

The new [JSON Schema](benchmark-agent-m2.1-summary.schema.json), version `0.2.1-qualification-v1`, is independent of the unchanged M1/M2 local-report schemas. It uses closed objects recursively, bounded strict numeric types, fixed enums and fixed public catalog references. There is no arbitrary metadata, string label, attachment or log field. Parsing rejects unknown fields, duplicate keys, non-finite/overflow values and input above 64 KiB. Serialization revalidates nested constructed/mutated objects.

All **three successful, fresh-process trials** are retained in attempt order. No best-trial selection, invented metric, interpolation, confidence interval or prediction is introduced.

| Observation | Value, method and uncertainty carried with it |
| --- | --- |
| Prompt throughput | Actual uncached `prompt_n / prompt_ms * 1000`, tokens/sec, `llama_cpp_native_v080`, prompt scope, native counters and counter resolution |
| Generation throughput | Actual `(predicted_n - 1) / predicted_ms * 1000`, tokens/sec, decode-step scope; actual generated count and decode steps distinct; clamp/zero/non-finite durations rejected |
| TTFT | Actual client monotonic milliseconds to first valid token event, clock resolution, loopback scope; transport/queueing/buffering upper-bound limitation |
| Sampled RAM | Actual root-process RSS sampled maximum in exact bytes, `linux_proc_stat_rss`, page granularity, 100 ms requested interval, sample/missing counts, maximum gap and relative sample window; missing-sample coverage flag preserved |
| Startup | Actual launch-to-ready milliseconds, `monotonic_readiness`, clock resolution and readiness polling interval; includes initialization/polling |
| Native model load | Explicit null/unavailable with reason; startup is never substituted |
| GPU memory | Explicit null/not applicable for this CPU-only profile |

Aggregate **token counts** and durations are necessary to reproduce the throughput arithmetic; no token content, token ID, token array, prompt or completion is retained. Validation checks exactly 512 processed, zero reused, 128 generated and 127 decode steps for this pinned protocol; every counter supplied for a rate must agree with its full trial snapshot. Phase-specific omissions remain null; the other phase's duration and derived decode steps are not invented. Required metric status, units, scope, method, positive values, page-multiple RSS and sampling/coverage consistency are checked. Client clock metadata must match the environment. Requested context/batch/microbatch/slot/trial settings and the runtime's actually exposed settings are retained separately; unexposed batch/offload/thread values stay null and `partial_effective_settings` remains explicit.

The worker first completes existing real-report, scientific and owned-process cleanup checks. Only then can it project the summary. Test-only reports or any `test_double` observation are refused by production projection. Records distinguish `measured_observation`, `simulated_fixture` and `unverified_report`; fixture sources cannot claim measured provenance. The artifact staging gate accepts only the trusted worker's measured-observation form, bound again to the approved source and plan. Every form stays `verification=unverified`, `comparison_eligibility=ineligible_qualification_only`, `publication=not_approved` and `agent_uploads=disabled`.

These checks validate structure and internal consistency, **not authenticity or instrument accuracy**. An external JSON claim, a plausible number or a claimed measured label is not attestation. There is no ingestion endpoint or automatic promotion into the estimator, database, community dataset, rankings or calibrated evidence. Compromised trusted code/maintainer credentials remain outside this boundary.

## Reproducibility metadata and exclusions

The summary includes the reviewed application source SHA and canonical plan digest, protocol/agent/source-schema versions, fixed official public Qwen model catalog entry/revision/content hash/license, and the runtime's pinned source/version observations. The [plan](../tools/qualification/plan.json) pins acquisition, workload, CMake recipe and resource budgets.

Environment metadata is limited to Ubuntu 24.04/x86_64, **numeric** kernel and Python versions, logical CPU affinity count, page size, monotonic clock resolution, and verified cgroup memory/swap/CPU quota/period/task limits and loopback-only networking. Kernel suffixes/build strings are discarded. Raw OS strings, hostname, CPU product strings, machine/device IDs, serials, MAC/PCI/IP addresses, PID/cgroup paths, usernames, actor/run IDs, wall-clock timestamps, uptime, environment dumps, private artifact hashes/names, executable/model/personal paths, prompts, completions, token IDs, secrets and raw stdout/stderr are excluded. Public source/catalog digests are reproducibility references, not hashes of personal artifacts.

Hardware identity, exact runner image/compiler/libc versions and toolchain are deliberately not captured in this first contract. The OS/runner label is pinned; the complete VM/toolchain is not. Metadata minimization limits identification but cannot promise anonymity: GitHub's ordinary run/artifact/audit metadata identifies the repository and approving actor outside the summary. Private artifact access follows repository read permissions, not just the approving maintainer.

## Artifact boundary, retention and deletion

The isolated unprivileged worker writes only an approved schema projection to a new 0600 file. Raw agent reports remain in memory; native/build logs go to the null device. After the worker service ends, a fixed privileged reader checks regular-file type, owner, 0600 mode, single link and size, refuses symlinks/FIFOs/devices, and reads at most 64 KiB plus an overflow byte. It never prints values. The trusted parent revalidates the schema, consent, live private visibility and source/plan binding, writes canonical bytes to a new 0700 staging directory/0600 file, then emits only a constant ready signal.

The SHA-pinned `upload-artifact` step has one exact path (no glob/directory/raw-report/log/cache attachment), fixed artifact name **`m2-private-sanitized-summary`**, one-day retention, and no automatic retry. Authorization metadata remains a separate one-day artifact. The agent never receives artifact credentials and has no external network in its execution scope. No measured value is placed in a job summary, annotation, output variable, console log, PR, commit, release or public dataset.

An always-run cleanup removes local staging, scratch, grant and scopes after the optional artifact transfer, including failure. A forced VM/job cancellation may prevent final cleanup; hosted-VM disposal is the last boundary. GitHub retention/deletion follows platform behavior; delete the artifact manually sooner if needed. Maintainers must not change visibility while evidence exists and must review/delete stored artifacts before any later visibility change. Visibility checking and artifact creation are separate API operations, so repository administrators can create a race or later expose copies; this code cannot lock repository visibility. This PR changes no visibility settings.

Downloading or sharing an artifact creates another copy whose retention this workflow cannot control. Approval of private one-day retention is not approval for such redistribution. A failed/ambiguous upload is not retried automatically. Review run metadata and delete partial/retained artifacts if necessary; a new attempt needs fresh execution and retention approval.

## Costs and scientific limits

The configured job budgets stay **2 + 30 minutes**, with a 3 GiB scratch filesystem, acquisition/build/run deadlines, 4 GiB build/3 GiB measurement memory caps, zero swap, bounded CPU/tasks and three trials. The earlier planning figure at the documented Linux overage rate is approximately **$0.192** before included minutes, rounding, tax, platform behavior and pricing changes; it is not a spend guarantee. Optional evidence adds at most 64 KiB for one day per successful explicitly approved run, subject to account artifact-storage billing/retention policy. Ordinary PR CI consumes its usual separate minutes. Review current [Actions pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing) and account budgets before enabling anything; no billing setting changes here.

Shared virtual CPUs, unknown host contention/thermal/cache state, page-backed/shared RSS, missed peaks, sampling overhead/gaps, SSE buffering, polling delay, partial effective settings and unpinned image/toolchain prevent laboratory-grade comparisons. Three trials provide per-run observations, not a confidence interval or representative hardware population. Only this small official CPU model/profile is scoped; GPU, local consumer hardware, other models and estimator accuracy remain unqualified.

Summaries exist only after **all** checks and trials succeed. Failed/timeout/cancelled runs retain constant workflow status, not numerical partial evidence; always inspect all run outcomes when assessing reliability. Successful artifacts alone are a selection-biased sample, unsuitable for completion-rate studies or calibration. Cleanup records indicate owned processes are no longer running (including a transient zombie), not an independently attested absence of every possible process. Negative deadline/parent-death paths remain tested with controlled synthetic processes; no extra real negative benchmark runs are authorized.

## Review and future first-run procedure

1. Review this PR, schema and tests; merge/enable only through separate later decisions. This preparation does neither.
2. At that later approved time, verify private visibility, collaborator access, Actions/API/billing prerequisites and unchanged official source/model/license pins in the guide. Obtain the current main SHA and `python3 -m tools.qualification plan` digest. Do not download a replacement artifact or silently relax a failing check.
3. Follow both manual dispatches above, deliberately choosing discard or private retention. Recheck consent and plan after any source change or expiry. No scripted terminal input is used.
4. For approved retention, manually inspect the one-day private artifact against the schema and pinned plan before expiry. Check all three trials, rates/counters, TTFT/startup methods, RSS windows/gaps, unknown fields/settings, cleanup status and uncertainty flags. Do not treat a successful status or synthetic CI as empirical qualification.
5. Record any later human qualification decision separately, with its limitations and its own authorization. Public sharing, dataset submission and calibration require separately reviewed design and consent; none is provided here.

See [verification and reproducible test commands](M2_1_PRIVATE_EVIDENCE_VERIFICATION.md). No real observations are supplied as examples or fixtures in documentation.
