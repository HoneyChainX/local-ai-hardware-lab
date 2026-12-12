# RunAtlas AI — local beta quick start

Status: development candidate, not a published tag. The proposed product label is v0.1.0-beta.1, subject to maintainer review. The main branch contains the merged local beta candidate. Use an exact reviewed commit until a release exists.

## Prerequisites and setup

Git, Python 3.12+, uv, Node.js 24/npm, Docker Engine with Compose, and a POSIX shell. Linux is the reference environment; WSL2 is the suggested Windows path. Native Windows/macOS full-stack installations are not qualified. No GPU or model weights are necessary.

```sh
git clone https://github.com/HoneyChainX/runatlas-ai.git
cd runatlas-ai
bash scripts/prepare-local-beta.sh
```

For reproducible testing, replace the branch checkout with the reviewed commit SHA from GitHub Actions. The helper preserves existing data, refuses non-default .env files, installs locked dependencies, starts only the loopback database, applies migrations, and builds the frontend. It does not download any model or launch a benchmark. Internet access is required to restore dependencies and the database image. For custom configuration use [manual installation](INSTALLATION.md); do not expose default credentials or bind services to the public network.

Run the API in one terminal:

```sh
set -a; . ./.env; set +a
uv run uvicorn lahl_api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Run the web UI in another terminal:

```sh
set -a; . ./.env; set +a
npm start
```

Open http://127.0.0.1:3000. API health: http://127.0.0.1:8000/api/v1/health. Developer API: http://127.0.0.1:8000/api/developer/v1/docs. Use Ctrl+C to stop each foreground service; docker compose stop preserves database records. Do not delete the database volume to troubleshoot.

## First ten-minute test

1. Open the literacy guide and academy. Complete the self-checks.
2. Load a synthetic teaching example and estimate the first computer. Confirm experimental status and synthetic provenance.
3. Compare both computers. Verify compatibility and theoretical memory fit are separate.
4. Generate a workload passport and preview/download its reduced JSON locally. Change a model field; the previous result must disappear.
5. Explore capacity alternatives with a larger RAM/VRAM value. This does not prove a physical upgrade or faster execution.
6. Map the configured computers and try guided compatibility, model screening, context comparison and ownership cost.
7. Inspect caller-supplied Llama metadata in Model Explorer. Missing fields must remain unknown. Do not enter private model paths, prompts, secrets or identifying labels.
8. Optionally invoke the separate local CLI discovery with explicit consent. The browser never automatically scans the device.

## Evidence and release boundaries

All analytical estimates are experimental; examples are synthetic. The CPU measurement adapter is implemented but actual device/model/runtime qualification remains pending. No calibrated throughput, latency, empirical accuracy, public upload service or public benchmark database exists. Only local single-user operation is supported. The optional MCP transport, real remote retrieval and expanded graphics providers remain previews or incomplete; refer to the acceptance checklist.

For a tagged release, replace the development checkout with the exact published tag. The [candidate release notes](releases/v0.1.0-beta.1.md) describe the initial scope. CI now also runs the same setup helper on a fresh Linux runner with a disposable database and production browser tests; check the result for the exact commit.

Report reproducible software defects using the [issue template](../.github/ISSUE_TEMPLATE/beta-feedback.md). Do not post private data, credentials, raw reports or security vulnerabilities publicly.

For a lightweight local discovery-only GUI and manual transfer to the Web preview, see [Desktop Companion](DESKTOP_COMPANION.md).
