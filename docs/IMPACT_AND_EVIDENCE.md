# Impact, evidence, and community roadmap

## Mission

Local AI Hardware Lab (LAHL) aims to reduce uncertainty when developers choose hardware for local language-model workloads. A transparent, reproducible memory budget is useful before hardware purchase or runtime setup, especially when access to compute is limited. The project is not a performance leaderboard or a validated purchasing recommender today.

## What exists today

- An experimental deterministic Python memory estimator and synthetic catalog, with a typed FastAPI API, Next.js UI, and versioned PostgreSQL snapshots.
- Comparison of candidate configurations using a shared workload, with separate theoretical memory fit and runtime compatibility.
- Apache-2.0 licensing and documented test and installation procedures.
- An unreleased, opt-in local CPU llama.cpp benchmark agent implementation; empirical qualification and community submission are not yet available.

See the [README](../README.md), [release verification record](RELEASE_VERIFICATION_v0.1.0.md), and [agent roadmap](BENCHMARK_AGENT_V0.2_ROADMAP.md). Historical software verification does not establish hardware prediction accuracy. There is no published product release or verified benchmark dataset at the time of drafting; reassess these statements before any external reporting.

## Milestones for demonstrable public value

| Priority | Target | Acceptance evidence |
|---|---|---|
| P0 | Prepare a reproducible v0.1.0 release | Verify the exact candidate commit, CI and install checks; maintainer reviews release notes and independently authorizes publication. |
| P0 | Simplify first-time use | Document a minimal estimator-only workflow; an independent contributor reproduces it without a GPU or database. |
| P0 | Resolve real CPU qualification blockers | Review the current preflight findings and preserve all approval, license, privacy, and resource controls. Record observed outcomes only when a real run is separately authorized. |
| P1 | Establish empirical evidence protocol | Document exact workload/runtime versions, attempted and valid trials, unavailable metrics, and reproducibility limitations. No public observations until the applicable publication and consent gates are met. |
| P1 | Independent contribution | Publish focused contribution tasks, review external feedback, and reproduce at least one external installation report. |
| P2 | Expand hardware coverage | Follow M3/M4 platform-specific qualification gates before claiming NVIDIA, AMD or Apple measured support. |
| P2 | Publish reusable interfaces | Evaluate packaging the standalone estimator and schema; preserve versioned evidence and document stable API contracts before making compatibility promises. |
| P3 | Community dataset and calibration | Follow M5–M7 privacy/ingestion gates, define independent holdouts, and evaluate error and coverage before numerical accuracy claims. |

## Impact reporting

Maintain dated snapshots of the following indicators, linking each number to its source and recording the measurement window. Unknown is not zero. Do not infer active users from stars, visits or clones.

| Indicator | Evidence source | Interpretation |
|---|---|---|
| Stars, forks | GitHub repository metadata | Interest, not active use |
| Unique external contributors and merged PRs | GitHub contribution/PR records | Community maintenance participation |
| Published releases and downloads (when available) | GitHub Releases API or package registry | Distribution, not unique people |
| Independent installation reports | Public issues with voluntary reproducible evidence | Successful reproductions, not total adoption |
| External projects using LAHL | Public dependency links or voluntary documented references | Confirmed downstream use only |
| Qualified device/runtime combinations | Reviewed, consented qualification records | Tested combinations only; not general compatibility |
| Prediction evaluation | Versioned protocol, independent test set, measured errors/coverage | Available only after empirical validation |

Keep software test counts separate from benchmark trials. Record failed trials and unavailable metrics; never replace missing values with synthetic results. No fabricated testimonials, downloads, dependents or accuracy claims.

## Sustainability and outreach

Use a focused, reviewable backlog and the [contribution guide](../CONTRIBUTING.md). Seek feedback from local AI and open-source communities on specific reproducible workflows, rather than requesting artificial stars. Request only voluntarily shared, non-sensitive evidence. Publish an accessible quick start and documented limitations before broad outreach.

Potential resource needs: maintainer development time, CI, documentation, accessibility testing, reproducible test hardware access, and qualified empirical validation. Any external support should be used in line with its terms, applicable eligibility requirements, and the project's privacy and evidence rules.
