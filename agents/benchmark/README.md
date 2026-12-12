# Community Benchmark Agent — M1 offline core and M2 CPU adapter

**Development version 0.2.0a2; no release published.** M1 remains the default offline core. M2 adds a real pinned Linux CPU llama.cpp adapter, tested with deterministic protocol fixtures. **Real-runtime/device qualification is pending** because no approved executable/model was supplied; no measurements have been fabricated. GPU providers and uploads remain later milestones.

From the repository root, install only the agent and its schema using the lockfile:

```bash
uv sync --frozen --package lahl-benchmark-agent --no-dev
uv run --no-sync lahl-benchmark capabilities
uv run --no-sync lahl-benchmark plan --executable /local/llama-server --model /local/model.gguf
```

No PostgreSQL, Node, account, model download, runtime installation, or Internet connection is needed **after installing dependencies**. The plan prints private paths only to your local terminal; do not share it. M1 does not open/probe the selected executable or artifact.

```bash
uv run --no-sync lahl-benchmark run --executable /local/llama-server --model /local/model.gguf --output report.json
uv run --no-sync lahl-benchmark preview report.json
uv run --no-sync lahl-benchmark export report.json --output reviewed-copy.json
```

`run` requires both a terminal input and output, displays the concrete plan, and requires typing **RUN** exactly. Enter/EOF declines; piped input, environment variables, and `--yes` cannot grant consent. In M1 an approved run returns **exit 3**, `not_run / adapter_not_implemented`, no trials, and `evidence: none`. It runs no subprocess and invents no observations. `--output` is optional and grants only local export permission. Exit 0 means a read-only/export command succeeded; exit 2 means refusal/invalid input or disabled upload; interrupt exits 130.

Exports create a **new** owner-readable/writable file (0600 on supported POSIX filesystems); existing files and symlinks are refused. No raw diagnostic files or default report directory are created. `preview` displays all canonical JSON bytes, size, digest, unavailable fields, and local-only/unverified status. `upload` always fails locally without any DNS/socket attempt. There is no destination, credential configuration, upload queue, or transport dependency.

See the [M1 implementation and privacy guide](../../docs/BENCHMARK_AGENT_M1.md) for the API, security boundaries, tests, and limitations. The repository and both new packages use the [Apache License 2.0](../../LICENSE). Third-party runtime/model licenses remain separate.

To opt into M2, first read the [exact prerequisites, methods, security limits, and real-run qualification recipe](../../docs/BENCHMARK_AGENT_M2.md). Supply your own trusted **llama.cpp v0.8.0** executable and legally usable monolithic text GGUF; the agent downloads neither:

```bash
uv run --no-sync lahl-benchmark capabilities --adapter llama-cpp
uv run --no-sync lahl-benchmark plan --adapter llama-cpp --executable /trusted/llama-server --model /licensed/model.gguf
uv run --no-sync lahl-benchmark run --adapter llama-cpp --executable /trusted/llama-server --model /licensed/model.gguf --output local-report.json
```

M2 displays/requires fresh terminal consent, then uses three fresh CPU processes by default, one thread, fixed workload, hard startup/request/session deadlines, and owned-group cleanup. It reports actual native processing/decode rates, instrumented TTFT where available, sampled root RSS, startup-to-ready, observed settings, and explicit unavailable values. **Native model-load duration and unexposed effective batch/thread/offload fields remain null**; startup is not relabeled model-load time. No upload is enabled, and no public model identity or dataset is created. See the [M2 verification record](../../docs/BENCHMARK_AGENT_M2_VERIFICATION.md).

## Local report explorer (preview)

```sh
uv run lahl-benchmark explore --consent report-a.json report-b.json
```

Explicitly selects up to 100 local report files on POSIX systems. Reports are validated using existing secure file I/O, deduplicated in an ephemeral in-memory index, and summarized as counts by protocol, outcome and evidence. No report IDs, file paths, raw observations, public comparisons, network request or persistent index is emitted. Invalid reports abort the command without partial output. This is not a public benchmark database or real-performance ranking.
