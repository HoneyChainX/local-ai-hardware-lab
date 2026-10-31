# Install the v0.1.0 product release candidate

Status: release preparation only. No `v0.1.0` tag or GitHub release has been published by this change. Use a reviewed commit from the release-preparation PR, or the verified MVP base `bf0b69ad9bf260406ed3dd9980f74fe9ca3b7459`; use the eventual release tag only after a maintainer actually creates it.

The first product release includes estimator/API **0.1.1**. Do not downgrade internal versions to match the product's v0.1.0 label: stored predictions need their original estimator version to remain meaningful.

## Prerequisites

- Git, Python 3.12+, uv, Node.js **24**, and npm.
- PostgreSQL **17**, or Docker Engine with the Compose plugin for the supplied database service.
- A POSIX shell for the supplied commands and npm scripts. Linux is verified. Windows users should use WSL2 for these instructions; native Windows installation is not verified. A host capable of running the UI is separate from the hypothetical hardware being estimated.
- Ports 3000, 8000, and 5432 available on loopback, or explicitly configured alternatives. Changing the web port also requires a corresponding local `LAHL_UI_ORIGINS` entry.

No GPU, model download, llama.cpp executable, or external inference service is required for this release. It calculates analytical estimates and does not run models. Internet access is needed for first-time dependency, image, and browser-tool downloads.

## Fresh installation

Clone the repository using access already granted to your GitHub account, and check out the reviewed commit you intend to run:

```bash
git clone https://github.com/HoneyChainX/local-ai-hardware-lab.git
cd local-ai-hardware-lab
git checkout bf0b69ad9bf260406ed3dd9980f74fe9ca3b7459
uv sync --frozen
npm ci
docker compose up -d --wait
cp .env.example .env
```

The checkout shown above is the verified merged MVP base, not a substitute for a future published release tag. To include this PR's release documents, check out its reviewed commit instead.

The example `lab` credentials are for the local development database. Compose binds PostgreSQL to `127.0.0.1`; do not expose these credentials or services publicly. For an existing PostgreSQL installation, create a dedicated empty database and set `DATABASE_URL` to its SQLAlchemy psycopg URL. Migration 0002 needs permission to create a function and triggers. Do not point clean-install or test commands at a database containing personal or production data.

Load configuration in each terminal used to run the services:

```bash
set -a
. ./.env
set +a
```

`.env` is not automatically loaded by the Python API. The explicit shell step also supplies the repository-root configuration to Next.js. Keep `.env` untracked.

Apply migrations before starting the API:

```bash
uv run alembic -c services/api/alembic.ini upgrade head
uv run alembic -c services/api/alembic.ini current
```

Expected migration head: `0002_snapshot_guards`. A clean installation creates the five snapshot tables and the Alembic version table; it seeds no predictions or benchmark results. The append-only triggers protect UPDATE/DELETE/TRUNCATE operations. Privileged database owners can change the schema; this is not tamper-proof storage.

Start the API:

```bash
uv run uvicorn lahl_api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal, load `.env`, then build and start the production frontend:

```bash
npm run build
npm start
```

Open `http://127.0.0.1:3000`. For development, `npm run dev` replaces the build/start pair. The frontend proxies `/api/v1/*` to `API_ORIGIN`, normally `http://127.0.0.1:8000`; set it before building. API docs are at `http://127.0.0.1:8000/docs`.

Check readiness without sending any model data:

```bash
curl --fail-with-body http://127.0.0.1:8000/api/v1/health
```

Expected fields include `status: "ok"`, `database: "ready"`, `estimator_version: "0.1.1"`, and `telemetry_enabled: false`. A 503 can indicate an unavailable database, missing columns, or an outdated migration revision. Apply migrations rather than bypassing readiness checks.

## Upgrade, tests, and data handling

Back up any database you need to preserve before upgrading. Sync locked dependencies and run `alembic upgrade head`; existing snapshots keep their input data and estimator version. Old estimator v0.1.0 results are not silently corrected—rerun the configuration to obtain a v0.1.1 estimate. Roll back application/schema versions together only as a deliberate maintenance action; do not run `downgrade base` against retained data.

Create a separate test database **once**; its name must end in `_test`:

```bash
docker compose exec -T postgres createdb -U lab lab_test
export TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lab_test
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
npm run api:types:check
npm run typecheck
npm test
```

Database tests isolate and remove their own temporary schemas. If `TEST_DATABASE_URL` is absent they are explicitly skipped; that is not full release verification. If `lab_test` already exists, use it only if it is your intended disposable test database, or create a different name ending in `_test`.

For the production browser check, stop API/frontend processes occupying ports 8000/3000 and point the browser harness at the disposable database:

```bash
export DATABASE_URL="$TEST_DATABASE_URL"
uv run alembic -c services/api/alembic.ini upgrade head
npm run build
npx playwright install --with-deps chromium
CI=1 npm run test:e2e
```

Playwright starts fresh services and writes synthetic test estimates into that database. It does not reuse running servers. Browser dependencies may require OS package installation; follow the tool's instructions for your machine. No GPU benchmark is involved.

`docker compose stop` preserves the named database volume. Volume deletion is destructive and is not an installation or upgrade step. There is no prediction-history or delete-record UI in this MVP.

## Known limitations

- Estimates are **experimental**, with user-supplied overhead/headroom ranges rather than empirical prediction intervals. Synthetic profiles are examples, not verified computers/models or measured overhead defaults.
- Artifact file bytes are a proxy for resident weights. Host copies, staging, repacking, loading peaks, and additional allocator alignment must be covered by explicit assumptions.
- Initial runtime compatibility is narrow and documented rather than executed/probed. A memory fit does not establish a working driver, build, artifact, model context quality, or execution speed.
- Shared/unified memory, multi-GPU/eGPU, SSD offload, quantized KV blocks, advanced attention variants, and exact tensor/layer offload placement remain unmodeled.
- Local, single-user use only: no public-hosting authentication, request idempotency, automatic retries, benchmark runner, or benchmark upload endpoint. A timed-out request may have been saved; the UI reports that uncertainty.
- Application and Next.js telemetry are disabled. Do not put sensitive information in free-text descriptive labels. The application does not request prompts, serial numbers, personal model paths, or hardware identifiers.
- Repository code is licensed under the [Apache License 2.0](../LICENSE), adopted on main in `7b3e81a`. Third-party dependencies, models, and runtime binaries have separate licenses; verify their terms before use/redistribution. The unreleased agent has a separate [installation guide](../agents/benchmark/README.md) and [M2 qualification prerequisites](BENCHMARK_AGENT_M2.md); real-runtime/device qualification is pending and uploads remain disabled.

See the [draft release notes](releases/v0.1.0.md), [verification record](RELEASE_VERIFICATION_v0.1.0.md), and [MVP scientific specification](MVP_SPEC.md) for the exact release scope.
