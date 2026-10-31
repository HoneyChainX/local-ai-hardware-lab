# Community Benchmark Agent — M1 offline core

**Development version 0.2.0a1; no release published.** M1 implements the offline core from the [roadmap](../../docs/BENCHMARK_AGENT_V0.2_ROADMAP.md). It cannot yet measure a model. The llama.cpp adapter is M2; GPU providers and uploads are later milestones.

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
