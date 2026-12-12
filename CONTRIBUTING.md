# Contributing to Local AI Hardware Lab

Thank you for helping make local AI hardware decisions more transparent and reproducible. This project is Apache-2.0 licensed. Read the [README](README.md) for scope, the [installation guide](docs/INSTALLATION.md) for setup, and the [evidence and community roadmap](docs/IMPACT_AND_EVIDENCE.md) for priorities.

## Good first contributions

- Improve setup instructions or reproduce a clean installation; report the exact OS, versions, and commit without personal details.
- Add deterministic estimator regression tests for memory boundaries, missing metadata, or MHA/GQA/MQA layouts.
- Improve UI explanations of experimental estimates and unknown compatibility.
- Propose a runtime or model metadata rule with pinned primary-source documentation and explicit limitations.

Open an issue describing the problem and proposed scope before substantial work. Keep pull requests focused and include reproduction steps, test commands/results, and any limitations. Do not claim tests were run if they were not.

## Development checks

For the complete local setup and test database instructions, follow the README. Common checks:

```sh
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
npm run api:types:check
npm run typecheck
npm test
npm run build
```

Database integration tests require the documented isolated test database; otherwise they may skip. Browser tests and benchmark-agent checks are described in the corresponding guides. Report skips explicitly. Do not use production or personal data in tests.

## Evidence and privacy

- Analytical estimates remain experimental. Synthetic examples and test doubles are not observed hardware results.
- Follow the [benchmark roadmap](docs/BENCHMARK_AGENT_V0.2_ROADMAP.md) and [M2 guide](docs/BENCHMARK_AGENT_M2.md). Real qualification requires the documented explicit approval and prerequisites. Do not bypass resource or privacy gates.
- Do not post raw benchmark outputs, prompts, logs, credentials, paths, hardware identifiers, or personal information in public issues or pull requests. Do not submit reports through an unofficial upload path.
- Cite the relevant upstream version/commit and respect third-party model, code, and dataset licenses.
- For suspected security vulnerabilities, do not post secrets or exploit details publicly; contact the maintainer to arrange a private reporting channel.

## Review checklist

- [ ] Scope and user impact are described.
- [ ] Changes are tested or untested/skipped checks are identified.
- [ ] Documentation and generated types/fixtures are updated if affected.
- [ ] Synthetic, experimental, and measured evidence remain distinct.
- [ ] No private data, secrets, or unlicensed assets are included.
