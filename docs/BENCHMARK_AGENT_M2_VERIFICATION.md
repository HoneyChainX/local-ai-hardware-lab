# M2 verification record

Verified 2026-10-31 on `feat/benchmark-agent-m2-llama-cpp`, based on main `26c95fa` after PR #4. New agent/schema development version: **0.2.0a2**. These are software tests, not benchmark results.

**Implementation:** real pinned Linux CPU adapter, independent guardian, native counter/SSE client, RSS sampler, observed settings/counter records, local summaries, and M1 privacy/consent integration.

**Automated verification:** the production implementation is exercised with deterministic unit data and explicitly test-only local protocol processes. No llama.cpp executable/model was available or downloaded. Numerical fixtures never represent real measurements; reports stay `test_only: true`, `evidence: none`, and production export rejects them.

**Empirical qualification:** **pending**. No actual llama.cpp/model/device run, instrument-accuracy validation, empirical calibration, platform qualification, or public dataset is claimed. M2's roadmap real-run completion evidence remains outstanding. The user explicitly requested fixture-based completion at this stage. See [prerequisites and reproducible qualification steps](BENCHMARK_AGENT_M2.md).

Environment: Linux x86_64; Python 3.12.14, uv 0.12.23, Node 24.19.0, npm 11.9.0, locked dependencies, PostgreSQL 17. A new task-owned `lahl_m2_test` database was used; existing records were preserved.

| Check | Result |
| --- | --- |
| Full Python/database suite | **326 passed**, no skips: 109 MVP plus 217 agent/schema tests |
| Fresh standalone non-editable wheels | **217 passed**; FastAPI, SQLAlchemy, and estimator absent; Apache-2.0 distribution metadata verified |
| Controlled-runtime integration subset | **22 passed**, included above: actual local processes/sockets, simulated llama.cpp wire counters, all reports test-only |
| Offline unit/privacy subset | All sockets, DNS, and subprocess creation trapped; consent reuse/mismatch/expiry, privacy canaries, closed schemas, serialization/export protections retained |
| M2 network/security coverage | Parent client restricted to numeric loopback; no external/DNS attempts; foreign-listener and endpoint rejection, bounded framing/JSON/SSE, identity checks, ambient override rejection |
| Lifecycle coverage | Startup/request/session controls, unready/hung/dribbling/crashed runtime, cancellation, children, SIGTERM escalation, independent guardian deadline, EOF, and actual parent SIGKILL |
| Scientific contract | Processed/decode counts, cache reuse vs retained context, clamp/resolution/missing/nonfinite durations, independent metric availability, token-event framing, actual setting/counter deviations, sampled maxima/gaps/incomplete scope, and failure-excluding summaries |
| Ruff lint/format; whitespace | Passed |
| Report schema and synthetic MVP fixture drift | M2 schema regenerated; historical M1 schema and MVP fixtures unchanged |
| Clean installation/migrations | Empty database upgraded to `0002_snapshot_guards`; migration, immutability, rollback tests passed |
| Frontend checks | API types, TypeScript, **14 unit tests**, production build passed |
| Production Chromium flow | **1 passed**, local API/database with synthetic analytical requests |

Commands from the repository root:

```bash
uv sync --frozen
DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m2_test uv run alembic -c services/api/alembic.ini upgrade head
TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m2_test uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python scripts/export_benchmark_schema.py
git diff --exit-code -- docs/benchmark-agent-m2-report.schema.json docs/benchmark-agent-m1-report.schema.json
uv run python scripts/export_test_fixtures.py
git diff --exit-code -- apps/web/tests/fixtures
npm ci
npm run api:types:check
npm run typecheck
npm test
npm run build
DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m2_test CI=1 npm run test:e2e
```

Standalone test environment (choose a new path to force a fresh wheel build):

```bash
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m2-pr-check-20261031 uv sync --frozen --package lahl-benchmark-agent --no-editable --no-cache
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m2-pr-check-20261031 uv run --no-sync pytest -q agents/benchmark/tests agents/benchmark/integration_tests packages/benchmark_schema/tests
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m2-pr-check-20261031 uv run --no-sync python -c 'import importlib.util; import lahl_benchmark; assert all(importlib.util.find_spec(m) is None for m in ("fastapi", "sqlalchemy", "lahl_simulation"))'
```

GitHub Actions retains Python/PostgreSQL and frontend/production-browser jobs plus a standalone wheel job with separate offline-unit and controlled-runtime integration steps. The final feature-commit run is linked in the PR. No real model-sized downloads or benchmark jobs run automatically. No merge, publication, release, or repository visibility change is performed.

Remaining limits include trusted executable/file provenance, no hostile-binary sandbox/cgroups, Linux-only process supervision, stock runtime's unavailable native model-load duration and partial effective settings, sampling/polling/clock/counter uncertainty, cache/thermal history, and all real hardware validation. These limits are detailed in the [M2 guide](BENCHMARK_AGENT_M2.md).
