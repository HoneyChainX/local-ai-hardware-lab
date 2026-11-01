# M2.1 evidence preparation — verification

Base: main `509e8fd` after PR #6. Branch: `feat/m2-1-private-qualification-evidence`. Qualification remains disabled by default. No real dispatch, model acquisition, upstream build, benchmark, merge, publication or visibility change is performed by this preparation.

All numeric test inputs are marked synthetic; tests create no empirical evidence or retained benchmark artifact.

| Check | Result |
| --- | --- |
| Complete Python/PostgreSQL suite | **529 passed**, no database skips; existing MVP/M1/M2 plus M2.1 contracts |
| Qualification contracts | **186 passed** within the full suite; network/process creation trapped in unit tests |
| Standalone installed wheels | **212 unit/schema tests + 22 controlled subprocess tests passed**; no API/database/estimator dependency; installed CLI still reports uploads disabled |
| Frontend | API types, TypeScript, **14 tests** and production build passed |
| Browser | **1 production Chromium flow passed** against local API/PostgreSQL using synthetic analytical requests |
| Database | New `lahl_m2_1_test` installation migrated to `0002_snapshot_guards` |
| Lint and compatibility | Ruff lint/format, unchanged M1/M2 schemas, new schema generation, API/fixture drift and whitespace checks passed |
| GitHub Actions | The PR's four ordinary CI checks report Python/database, standalone agent, web/browser and the synthetic Ubuntu 24.04 resource/handoff probe; inspect their live status on the PR |
| Real qualification | **Not run**; model acquisition, source build, real counters/cleanup and optional artifact delivery remain pending |

Local environment: Linux, Python 3.12.14, uv 0.12.23, Node 24.19.0, PostgreSQL 17, frozen dependencies. The managed container cannot run the hosted Ubuntu systemd probe locally; ordinary CI exercises that boundary using Python-only markers.

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run python scripts/export_benchmark_schema.py
git diff --exit-code -- docs/benchmark-agent-m1-report.schema.json docs/benchmark-agent-m2-report.schema.json
uv run python scripts/export_qualification_schema.py
# After committing the generated new schema:
git diff --exit-code -- docs/benchmark-agent-m2.1-summary.schema.json
uv run pytest -q tools/qualification/tests packages/benchmark_schema/tests
TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m2_1_test uv run pytest -q
uv run python scripts/export_test_fixtures.py
git diff --exit-code -- apps/web/tests/fixtures
npm ci
npm run api:types:check
npm run typecheck
npm test
npm run build
DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_m2_1_test CI=1 npm run test:e2e
```

A new task-owned PostgreSQL test database is migrated to `0002_snapshot_guards` before testing; existing data is preserved. The standalone locked wheel installation and controlled subprocess integration are also checked separately. Ordinary Ubuntu 24.04 PR CI extends the existing synthetic sandbox probe to exercise the bounded summary reader against a regular file, symlink, hardlink, FIFO, incorrect permissions and oversized input. Its payload is a constant test marker, not simulated performance data; no measurement adapter/model is imported or run.

Contracts cover default discard, separate retention phrase/checkboxes, expiry/source/plan/permission/visibility/replay protection, private staging, exact artifact path and retention, schema/version isolation, recursive privacy exclusions, strict numeric units/counters, throughput arithmetic, sampling/clock consistency, uncertainty disclosures, fixture rejection, and static failure messages. Passing these tests proves automated coverage of these behaviors, not real instrument accuracy, artifact delivery or empirical reproducibility. Actual end-to-end acquisition/build/measurement/retention remains pending a separately approved first attempt.
