# Decision tools (unreleased)

These tools use the existing experimental estimator. They do not run models, prove model quality, predict speed, or verify runtime execution.

## Model candidate screening

Use lahl_simulation.decisions.ModelCandidates with one explicit configuration, workload and 1–32 model artifacts. Call recommend(request). Results retain input order. A conditional candidate has documented compatibility and fits under the supplied memory assumptions; excluded means unsupported or known over budget; needs_evidence preserves unknowns; invalid means the combination failed validation. No quality ranking.

## Configuration optimization

Use ConfigurationCandidates with 1–32 explicitly supplied complete SimulationRequests. Call optimize(request). Supply separate context, placement, artifact and overhead assumptions for each scenario; no hidden defaults or synthetic artifact sizes. Results group by identical artifact, hardware, runtime and other workload constraints. Within each group, eligible candidates form a Pareto frontier maximizing context and minimizing upper RAM/VRAM budgets. Different quantizations are not compared as equivalent quality. Unknown, borderline and unsupported options never enter the frontier. This is a memory trade-off, not a runtime configuration generator or speed optimizer.

## Cost

Use lahl_simulation.value.CostScenario and ownership_cost. Provide dated purchase price, currency, average system watts, operating hours and tariff. The result is purchase plus electricity for the period, excluding maintenance, financing, tax, resale and other costs. Price-to-performance is explicitly null until comparable qualified observations exist. No exchange rates or prices are fetched.

## Optional MCP development server

The stdio wrapper registers six offline functions from lahl_simulation.agent_tools: memory_estimate, compare_hardware, compatibility, model_candidates, configuration_candidates and cost_scenario. No discovery, shell, HTTP calls, uploads or benchmarking are exposed. The core workspace has no MCP dependency.

In a separate Python 3.12 virtual environment, install the local simulation package and the optional transport requirements after reviewing the dependencies:

```sh
python -m pip install ./packages/simulation -r tools/mcp_server/requirements.txt
python -m tools.mcp_server.server
```

Configure an MCP client to launch that interpreter/module locally. Requests use typed schemas; responses may contain input labels and configuration data, so review the client's privacy settings. No public network transport is provided. The wrapper is a development prototype. The direct v1 SDK version is pinned and a separate synthetic stdio protocol smoke is configured in CI; transitive dependency locking and review remain outstanding. Do not expose it on a network. The core tool functions have automated tests; consult the new protocol smoke result for transport evidence.

To exercise the local transport using the [MCP Python SDK v1](https://py.sdk.modelcontextprotocol.io/v1/), run the protocol smoke from the repository root after reviewing dependencies:

```sh
uv run --isolated --no-project --python 3.12 --with ./packages/simulation --with-requirements tools/mcp_server/requirements.txt python -m tools.mcp_server.smoke
```

The test lists the six tools, runs synthetic cost arithmetic, and checks rejection of invalid input. It does not integrate with any specific AI application or qualify real hardware.

## Public benchmark database

The existing M2–M7 roadmap remains the authority. No public ingestion, publication, or database of qualified measurements exists. Existing local reports have withheld model identity and are comparison-ineligible; do not use them for public rankings.

### Private local report index (pre-ingestion foundation)

The standalone benchmark agent now includes an in-memory SQLite index in
`lahl_benchmark.local_index.LocalReportIndex`. A caller must explicitly supply exported
report bytes and consent for each import. Existing closed report validation is reused;
test-only and malformed reports are rejected. Identical canonical reports are idempotent,
and conflicting reuse of a run ID is rejected. Only summary metadata and a private
canonical digest are retained in memory; counts exclude raw observations and IDs.
Closing the index discards all data. There is no automatic import, persistent storage,
HTTP endpoint, public upload, qualification or promotion. This intentionally does not
fulfill the public benchmark database acceptance gate.

## Local developer API and CLI

With the existing local API running, interactive OpenAPI documentation at
`http://127.0.0.1:8000/api/developer/v1/docs` exposes POST operations:

| Path under /api/developer/v1 | Input |
| --- | --- |
| /compatibility | SimulationRequest |
| /models/recommend | ModelCandidates |
| /configurations/optimize | ConfigurationCandidates |
| /cost | CostScenario |

All routes remain stateless, under the parent local HTTP request boundary, and
have no access to network retrieval or execution. Optimization now includes a
compatibility assessment per candidate and an explicit experimental label.

Equivalent JSON file or stdin commands:
```sh
python -m lahl_simulation compatibility request.json
python -m lahl_simulation recommend models.json
python -m lahl_simulation optimize configurations.json
python -m lahl_simulation cost cost.json
```

The decimal representation is bounded to 12 fractional places, including trailing
zeroes. Invalid inputs return a validation error instead of an arithmetic failure.
The main Next.js application now includes an advanced Developer decision tools panel. It loads an explicit snapshot or blank cost template into an editable JSON request, then submits only when requested. It validates responses and displays decision reasons, frontier groups or cost; no server persistence or verified performance claim. The panel is an initial advanced interface, not a guided model catalog.

The web test suite includes mocked response rejection and real local API browser
integration for all four operations. CI also checks a non-editable SDK installation
without the API, database ORM, or benchmark agent. These checks do not establish
hardware performance or public deployment readiness.

## Guided decisions (unreleased)

The new Guided AI decisions panel supports compatibility for a selected current computer, screening the current model and explicitly selected synthetic teaching artifacts, a two-context comparison with explicit review of constant overhead assumptions, and a blank ownership-cost form. It uses the same stateless local API; there is no automatic discovery or live catalog. Results are hidden when the corresponding inputs change. The advanced JSON panel remains available for complex candidates and independent assumptions.

## AI Hardware Passport (unreleased)

POST /api/developer/v1/passport with a SimulationRequest or use `python -m lahl_simulation passport request.json`. The browser panel uses an explicit selected computer and the current model/workload. The versioned summary preserves synthetic/user-supplied origins and experimental evidence. Shortfalls are the positive parts of required lower/upper bounds minus declared capacity; unknown and unused resources have null shortfalls. Readiness is workload-specific, not a universal score. No purchase recommendation, hardware scan, upload, automatic storage, or verified execution is implied. The summary omits free-form input labels, but review it before sharing. Inputs changing invalidate the displayed result.

The passport browser panel provides a preview and explicit local JSON download. The reduced export retains resource and workload metadata, provenance and experimental status, but excludes arbitrary input labels and free-form reasons. It is not anonymous by guarantee or sufficient to reproduce the estimate. No upload, background download or server write occurs. A changed input hides the export until regeneration.

The capacity alternatives planner compares declared RAM and dedicated GPU memory against the original requirement range, with optional whole-GiB larger capacities. Blank inputs retain current capacity. Unknown and unused resources remain unavailable for comparison. Only the arithmetic changes; compatibility is not requalified, the original passport remains unchanged, and no physical upgradeability, speed, cost or purchasing claim is made. Calculations are local to the browser.

The standalone agent exposes the local count explorer as `lahl-benchmark explore --consent report-a.json report-b.json`. The secure POSIX file reader, closed schema, deduplication and ephemeral storage remain in effect. It does not publish reports or compare performance.
