# Actions qualification preparation — verification

Base: main `faeca4b` after PR #5. Branch: `feat/m2-actions-qualification`. No real workflow dispatch, model-weight download, upstream build, llama.cpp execution, merge, release or visibility change was performed during preparation. Official immutable model metadata, card/license text, and the small LFS pointer were read to verify pins; these are not benchmark observations.

| Check | Evidence |
| --- | --- |
| Qualification contracts | **76 passed** offline: explicit approval, exact scope/ref/actor/provenance, expiry/replay/rerun/fork rejection, artifact integrity/redirect credential isolation, model/license/filename/revision/hash checks, bounded I/O, manual-only workflow structure, resource commands, one-use trusted UI, scientific checks and test-only rejection |
| Complete Python/PostgreSQL suite | **402 passed**, no database skips; includes existing MVP/M1/M2 tests and the 76 new contracts |
| Frontend regression | API types, TypeScript, **14 unit tests**, production build passed |
| Production browser | Chromium flow against real local API/database with synthetic analytical requests; result linked in the PR |
| Formatting/contracts | Ruff lint/format, schema and synthetic-fixture drift, whitespace checked |
| Ubuntu resource enforcement | Separate ordinary-CI **synthetic** sandbox probe: same cgroup/private-network/read-only filesystem controls, no runtime/model acquisition or inference; its actual outcome is reported by PR CI |
| Manual workflows | Not dispatched. Maintainer identity/role, artifact API, acquisition/build, and empirical behavior on a real approved run remain unexecuted |

Local environment: Linux, Python 3.12.14, uv 0.12.23, Node 24.19.0, PostgreSQL 17, locked dependencies. A new task-owned `lahl_actions_test` database was migrated to `0002_snapshot_guards`; existing data was preserved. This managed container cannot validate an Ubuntu hosted VM's systemd namespace/cgroup behavior locally, so ordinary CI exercises that boundary with Python-only synthetic input.

```bash
uv sync --frozen
uv run pytest -q tools/qualification/tests
TEST_DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_actions_test uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python scripts/export_benchmark_schema.py
git diff --exit-code -- docs/benchmark-agent-m2-report.schema.json
uv run python scripts/export_test_fixtures.py
git diff --exit-code -- apps/web/tests/fixtures
npm run api:types:check
npm run typecheck
npm test
npm run build
DATABASE_URL=postgresql+psycopg://lab:lab@127.0.0.1:5432/lahl_actions_test CI=1 npm run test:e2e
```

On an ordinary `ubuntu-24.04` CI runner only, `python3 -m tools.qualification.sandbox_smoke` creates/deletes a bounded test filesystem and executes a Python-only probe. It must never be replaced by a real adapter/model run on PR/push CI. Neither manual qualification workflow is invoked by tests or by the ordinary CI workflow.

The exact reviewed plan digest, official artifact sources, authorization procedure, billing estimate, resource/retention boundaries, and remaining scientific/security limitations are in the [qualification guide](M2_ACTIONS_QUALIFICATION.md). Passing these tests makes the implementation reviewable; it is not empirical qualification, approval for a real run, or an accuracy claim.
