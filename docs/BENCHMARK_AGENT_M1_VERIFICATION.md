# M1 verification record

Verified on 2026-10-31 on branch `feat/benchmark-agent-m1-offline-core`, based on main `7b3e81a9e0e514b05e34c6f9a92eb5a35602dab4` (Apache-2.0 adoption). This records software tests, **not hardware benchmarks or empirical accuracy**. No runtime or model was executed, no benchmark dataset was created, and no upload, merge, tag, or release was performed.

Environment: Linux x86_64, Python 3.12.14, uv 0.12.23, Node 24.19.0, npm 11.9.0, PostgreSQL 17 (`postgres:17-bookworm`), locked Python/npm dependencies. The task used a newly created local database `lahl_m1_test`; existing development records were preserved.

| Check | Result |
| --- | --- |
| Full Python suite with PostgreSQL | **245 passed**, no skips: 109 existing MVP tests plus 136 new offline agent/schema tests |
| Fresh standalone non-editable wheel installation | **136 passed** in a separate environment containing only agent/schema runtime dependencies and their test dependencies; FastAPI, SQLAlchemy, and estimator imports absent |
| Agent privacy/network guards | All agent tests trap socket creation, DNS resolution, and subprocess launch, including swallowed attempts; no forbidden attempts |
| Ruff lint and formatting; diff whitespace | Passed |
| Generated local report JSON Schema | Regenerated and checked for drift; no example measurements included |
| Clean-install Alembic migrations | Empty task-owned database upgraded to `0002_snapshot_guards`; database migration/guard/transaction tests passed |
| Generated MVP API types and synthetic UI fixtures | No drift |
| Frontend TypeScript | Passed |
| Frontend unit tests | **14 passed** |
| Production Next.js build | Passed |
| Production Chromium browser flow | **1 passed**, real local API/database requests with synthetic analytical inputs |
| License packaging | Both new distributions declare `License-Expression: Apache-2.0`, include LICENSE, and use the exact license text adopted on main |
| Main CI baseline | [Run 41222904203](https://github.com/HoneyChainX/local-ai-hardware-lab/actions/runs/41222904203) passed on `7b3e81a`; feature-branch CI is linked on the PR |

Commands from the repository root:

```bash
uv sync --frozen
DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m1_test uv run alembic -c services/api/alembic.ini upgrade head
TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m1_test uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python scripts/export_benchmark_schema.py
git diff --exit-code -- docs/benchmark-agent-m1-report.schema.json
uv run python scripts/export_test_fixtures.py
git diff --exit-code -- apps/web/tests/fixtures
npm ci
npm run api:types:check
npm run typecheck
npm test
npm run build
DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m1_test CI=1 npm run test:e2e
```

Standalone check (select a new environment path for a clean rebuild):

```bash
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m1-final-wheels-20261031 uv sync --frozen --package lahl-benchmark-agent --no-editable --no-cache
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m1-final-wheels-20261031 uv run --no-sync pytest -q agents/benchmark/tests packages/benchmark_schema/tests
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m1-final-wheels-20261031 uv run --no-sync lahl-benchmark capabilities
UV_PROJECT_ENVIRONMENT=/tmp/lahl-m1-final-wheels-20261031 uv run --no-sync python -c 'import importlib.util; import lahl_benchmark; assert all(importlib.util.find_spec(m) is None for m in ("fastapi", "sqlalchemy", "lahl_simulation"))'
```

The newly supplied numbers in tests are explicitly test-double values, not observations. Test-only reports cannot be exported by production paths. Real CPU/accelerator measurements, runtime parsers, process-tree termination, sensor accuracy/overhead, macOS/Windows secure file I/O, and cross-platform comparability are **not verified** by these checks. See [M1 limitations and the M2 gate](BENCHMARK_AGENT_M1.md).
