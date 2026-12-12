# Developer platform roadmap

Scope: all eleven product extensions. This roadmap supplements the existing [benchmark roadmap](BENCHMARK_AGENT_V0.2_ROADMAP.md), not replaces it. The initial development branch adds a standalone CLI, stateless comparison helper and energy-cost arithmetic. No new runtime compatibility, measured performance, public dataset or release is established by this change.

## Architecture and dependencies

Keep the deterministic estimator independent of network, database, GPU and inference runtimes. Build optional adapters above it; never mix imported claims, analytical estimates and empirical observations. Use versioned, typed contracts and explicit unknowns. Existing API, immutable prediction snapshots and scientific boundaries stay intact.

| ID | Deliverable | Implementation and acceptance gate | Dependencies |
| --- | --- | --- | --- |
| P01 | Python SDK and CLI | Install simulation package independently; public typed requests/results; JSON stdin/file CLI; golden parity with estimate; test wheel in isolated Python 3.12 environment; publish only after release approval | Existing estimator |
| P02 | Compatibility API | Reuse compatibility reasons and source references; expose separate versioned read-only/stateless contract; schema and HTTP boundary tests; do not equate documented compatibility with actual execution | P01 |
| P03 | Energy and operating cost | Explicit average system watts, runtime hours, tariff and currency; decimal arithmetic, no invented power or tariff; separately label measured vs assumed inputs in future UI | P01 |
| P04 | Hugging Face integration | Optional, explicitly invoked metadata-only client; revision pinning, schema mapping, license/provenance and missing-field handling; no automatic model downloads; bounded responses, timeouts and mocked tests | P01, P02 |
| P05 | Ollama and llama.cpp adapters | Explicitly selected local endpoint or artifact; read-only metadata first; pinned versions and capabilities; no automatic execution/download; real qualification per benchmark roadmap | P01, P02 |
| P06 | Hardware discovery | Explicit local invocation, preview and minimal coarse metadata; Linux/Windows/macOS providers, no serials/hostnames or implicit network; distinguish installed and usable capacity; unsupported fields remain unknown | P01 |
| P07 | Model recommendation | Filter supplied candidates by memory fit, compatibility and workload requirements; explain exclusions/unknowns; quality and performance require independently sourced evidence; no unsupported ranking | P02, P04, P06 |
| P08 | Configuration optimizer | Bounded candidate generation over user-approved context, placement and artifact options; validate every candidate; return Pareto alternatives with assumptions; never infer that arbitrary byte splits are deployable | P02, P05, P07 |
| P09 | MCP server | Optional separately packaged local stdio tools for estimate, compare and cost; schema validation and bounded inputs; no shell, model download, benchmark execution or automatic network access; protocol and security tests | P01, P02, P03 |
| P10 | Open benchmark database | Complete M2 qualification, then platform providers; reviewed consent-bound upload, separate quarantine service, validation events, publication approval, retention policy; no synthetic public data; independent validation holdouts | Existing M2–M7 roadmap |
| P11 | Price-to-performance | User-supplied dated prices and currency first; comparable observed throughput from the same workload/protocol, then transparent ratios and energy costs; omit ratios when evidence is absent; no shopping or automatic purchases | P03, P10 |

## Delivery sequence

1. Foundation: P01, P02, P03. Add stateless SDK comparison and CLI, explicit energy arithmetic, tests and an isolated install check before release.
2. Metadata and adapters: P04–P06. Keep remote access opt-in, versioned, bounded and mockable. Record provenance and support gaps.
3. Decision tools: P07–P09. Explain every result, preserve unknowns and test deterministic behavior and security boundaries.
4. Empirical ecosystem: P10–P11. Do not skip approval, qualification, privacy or scientific gates; publish real evidence only when eligible.

## Current branch scope and verification

- P01: CLI and SDK comparison implementation, documentation and tests; package publication is not part of this branch.
- P02: stateless compatibility SDK and separate local HTTP API implemented; previous branch CI passed.
- P03: pure arithmetic helper and CLI, tests and documentation; cost UI is implemented; no power sensor is implemented.
- P04: explicit public pinned config retrieval and Llama mapping implemented; live retrieval, license and artifact verification remain pending.
- P05: opt-in loopback version/health probes implemented; actual runtime qualification pending.
- P06: opt-in coarse OS/architecture/total RAM discovery, optional Linux graphics vendor and AMD driver-reported totals, and local CLI implemented; usable capacity and cross-platform graphics qualification pending.
- P07: bounded model memory-fit screening exposed through SDK, CLI and stateless local API; no quality ranking.
- P08: explicit candidate memory/context Pareto analysis with reasons exposed through SDK, CLI and stateless local API; automatic candidate generation and runtime mapping pending.
- P09: optional stdio MCP wrapper and offline tool functions implemented; direct transport dependency pinned and synthetic stdio protocol smoke added; transitive lock, client qualification and final CI pending.
- P10: private in-memory report index and validation foundation implemented; public ingestion and publication remain gated by M2–M7; no qualified dataset exists.
- P11: dated purchase and electricity cost arithmetic exposed through SDK, CLI and stateless local API; throughput ratio unavailable pending comparable qualified measurements.
- Advanced web panel for compatibility, model screening, configuration frontier and cost implemented. CI passed at 2f324fc109340c4fd8de98db5907cb177ff4f08b (run 49012520024). RunAtlas identity and an educational literacy guide are now added; their verification is pending.
- Existing CI includes a new non-editable standalone SDK install/CLI smoke check; inspect results before merge. This branch does not start real benchmarks, download models, enable uploads, alter settings, or publish releases.

## Definition of done

Each feature needs reviewed code, tests for missing/invalid inputs and boundary conditions, versioned documentation, provenance, explicit limitations and passing applicable CI. Real measurement features additionally need approved real trials and reproducible evidence. New dependencies require lockfile and license review. Release and data publication remain separate maintainer decisions.

The guided decision UI adds no-JSON compatibility, model screening, context comparison and ownership-cost inputs; its unit and real-API browser tests passed (run 49022245043). The synthetic catalog is educational, not a live model registry.

A workload-specific AI Hardware Passport now summarizes provenance, conditional readiness, independent RAM/VRAM budgets, shortfall intervals and review steps through the SDK, CLI, local API and web UI. It is not a device certification or upgrade recommendation. Verification pending.

Passport export adds a reduced, versioned local JSON summary, preview, explicit download and stale-result protection. Automated verification pending.

Capacity-only upgrade exploration implemented in the passport panel, with independent shortfall arithmetic, no compatibility promotion and tests. Verification pending.

The learning guide now includes four interactive self-check exercises, and the capability map compares up to ten declared computers against the current exact model/workload through the stateless passport API. New browser verification pending. No universal readiness rating, real hardware measurement, or account tracking is introduced.

Release candidate scope, install steps, evidence and publication gates are consolidated in [RELEASE_READINESS.md](RELEASE_READINESS.md). Do not interpret passing software checks as qualification of physical GPUs or actual model execution.

Local benchmark explorer CLI added for explicit bounded report selection and aggregate counts. Public ingestion/qualification gates remain unchanged.
