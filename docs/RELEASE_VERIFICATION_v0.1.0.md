# v0.1.0 release-preparation verification

## Identity and scope

- Verified date: **2026-10-31 UTC**.
- Latest merged `main` at verification start: **`bf0b69ad9bf260406ed3dd9980f74fe9ca3b7459`** (PR #1 incorporating merged PR #2).
- Product release being prepared: **v0.1.0**; not tagged or published.
- Estimator/API/Python package versions: **0.1.1**; frontend package **0.1.0**. Preserve this distinction for prediction provenance.
- Database migration head: **`0002_snapshot_guards`**.
- Repository visibility observed: **private**. No visibility mutation, Git tag, or GitHub release operation was performed.

The release-preparation branch starts at the commit above. Its additions are documentation; no confirmed release-blocking code defect was found in this verification. Runtime/provider designs for v0.2 are not implemented capabilities or measured support claims.

## Verification environment

Linux execution environment, Python 3.12.14, uv 0.12.23, Node.js 24.19.0, Docker 28.4.0, PostgreSQL 17.11. Dependencies were restored with `uv sync --frozen` and `npm ci`. Observed backend versions include FastAPI 0.162.0, SQLAlchemy 2.1.6, psycopg 3.3.6, and Pydantic 2.14.2; the lockfiles remain authoritative.

A newly created disposable database with a name ending in `_test` was used. Existing development records/volumes were not deleted. Database tests created/removed their own temporary schemas. Test estimates were synthetic; no local GPU benchmark, real prompt collection, or runtime/model download was performed.

## Commands and results

| Check | Command / procedure | Observed result |
| --- | --- | --- |
| Latest main | Fetch origin, check out `main`, fast-forward, create the new preparation branch | Base SHA above |
| Backend/database | Set `TEST_DATABASE_URL` to the new database; `uv run pytest -q` | **109 passed**, no database skips |
| Standalone package | `uv run --no-cache --isolated --no-project --with ./packages/simulation --with ./packages/catalog --with pytest pytest -q tests/test_estimator.py tests/test_review_regressions.py` | **68 passed**, a subset run without FastAPI/PostgreSQL |
| Python quality | `uv run ruff check .`; `uv run ruff format --check .` | Passed |
| Frontend types | `npm run typecheck` | Passed |
| Frontend behavior | `npm test` | **14 passed** |
| Generated API types | `npm run api:types:check` | Matches FastAPI OpenAPI |
| Production build | `npm run build` | Passed |
| Browser/API integration | Set `DATABASE_URL` to the fresh migrated database; `CI=1 npm run test:e2e` | **1 production Chromium flow passed**, including simulation, comparison, missing metadata, evidence labels, and mobile overflow |
| Main GitHub Actions | Inspect run at the verified main SHA | Both Python and web jobs passed |

The browser tools emitted a benign `NO_COLOR`/`FORCE_COLOR` environment warning. It did not fail a check or indicate a prediction/measurement issue. Counts above describe software tests, not independent empirical measurements or accuracy.

Main workflow evidence: [run 41219346161](https://github.com/HoneyChainX/local-ai-hardware-lab/actions/runs/41219346161), push event at `bf0b69ad9bf260406ed3dd9980f74fe9ca3b7459`, completed successfully. The new PR's workflow is checked separately before handoff; a main run does not automatically verify a different release commit.

## Clean-install database and evidence checks

1. Create a new empty database rather than reusing a populated application's tables.
2. Run `DATABASE_URL=<disposable URL> uv run alembic -c services/api/alembic.ini upgrade head`.
3. Verify the only application/version tables are `hardware_profiles`, `model_artifacts`, `runtime_profiles`, `workload_profiles`, `predictions`, and `alembic_version`.
4. Verify revision `0002_snapshot_guards` and **zero rows in all five data tables before smoke requests**. There are no seeded predictions or benchmark records.
5. Check health against the migrated database: ready, estimator 0.1.1, telemetry false.
6. Submit all four catalog examples through the real API handler. Each returns HTTP 200, `evidence.level: experimental`, and synthetic model provenance. A client-supplied measured-evidence field is rejected with 422. Persisted prediction evidence levels are exclusively experimental.
7. Run `alembic upgrade head` again; it succeeds at the same head. The full database suite separately tests downgrade/re-upgrade, schema damage/version mismatch, append-only UPDATE/DELETE/TRUNCATE guards, and transactional rollback.

The frontend's response validator accepts only experimental estimate evidence. Its tests reject an unsubstantiated measured response, and the production browser test checks visible experimental/synthetic labeling. Reserved `measured`/`calibrated` enum names in shared schema definitions do not make the estimator emit those classes.

No benchmark observation tables or ingestion/upload endpoints are present. New v0.2 documents describe future acquisition methods and approval gates; they contain no invented benchmark dataset or measured metric values.

## Release preparation outcome and remaining gates

- No confirmed release-blocking software defect was found; no speculative implementation changes were made.
- The installation/limitations guide, changelog, and draft notes describe implemented v0.1 behavior and its unvalidated scientific scope.
- Product v0.1.0 includes corrected estimator v0.1.1; historical prediction versions remain unchanged.
- At the original verification baseline the license was unselected. That historical gate was subsequently resolved by adoption of the [Apache License 2.0](../LICENSE) on main in `7b3e81a`. Third-party assets still require their own license review. The test results above describe their stated original baseline; they are not reattributed to a later commit.
- Publication/tag creation, release assets/signing, visibility changes, and agent implementation were not performed by the original release-preparation PR. Subsequent unreleased [M1 offline core](BENCHMARK_AGENT_M1.md) is separate from this historical release verification. Final publication requires a separate maintainer decision and verification of the exact commit selected then.

Known scientific/product limitations are listed in [installation](INSTALLATION.md) and the [draft release notes](releases/v0.1.0.md). The [v0.2 architecture](BENCHMARK_AGENT_V0.2_ARCHITECTURE.md) and [roadmap](BENCHMARK_AGENT_V0.2_ROADMAP.md) establish future work without changing the existing evidence contract.
