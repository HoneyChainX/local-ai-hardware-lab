# Developer SDK (unreleased)

See [platform roadmap](DEVELOPER_PLATFORM_ROADMAP.md). This interface builds on the existing standalone Python package and does not require the web app, PostgreSQL, GPU, or an inference runtime. Python 3.12+ is required.

From a checkout of this development branch:

```sh
python -m venv .venv-sdk
. .venv-sdk/bin/activate
python -m pip install ./packages/simulation
python -m lahl_simulation --help
```

Dependency installation may access the configured package index. The installed CLI itself does not access the network. No registry publication is implied.

Use a JSON document conforming to the existing SimulationRequest schema, or CompareRequest for shared model/workload and 2–10 configurations. See the [README](../README.md) and the [schemas](../packages/simulation/src/lahl_simulation/schemas.py). For an example, extract a synthetic request from the [catalog JSON](../packages/catalog/src/lahl_catalog/data/examples.json); it is not hardware evidence.

```sh
python -m lahl_simulation estimate request.json
python -m lahl_simulation compare comparison.json
python -m lahl_simulation energy --watts 250 --hours 8 --tariff 0.60 --currency ILS
```

Use `-` instead of a filename to read stdin. Input is capped at 256 KiB. Results are JSON; invalid inputs exit with status 2 and a generic diagnostic. Outputs include user-provided request metadata, so do not publish them without review.

```python
from lahl_simulation import SimulationRequest, estimate
from lahl_simulation.schemas import CompareRequest
from lahl_simulation.sdk import compare

request = SimulationRequest.model_validate_json(open("request.json").read())
result = estimate(request)
print(result.compatibility.status, result.compatibility.reasons)
```

Comparison preserves input order and uses the same workload. Compatibility is documented/unknown/unsupported, not verified execution. No tokens/sec or empirical accuracy is predicted.

Energy arithmetic uses caller-supplied average system power, not GPU TDP or a measured value inferred from hardware. Energy = watts × hours / 1000; cost = kWh × tariff. The currency is a caller-supplied three-letter label; no conversion or current tariff lookup occurs. For the illustrative inputs above, energy is 2 kWh and cost is 1.20 ILS. There is no price-to-performance claim.

## Stateless compatibility API

Start the existing local API as documented in the main README. POST a SimulationRequest to
`http://127.0.0.1:8000/api/developer/v1/compatibility`. The response contains the estimator
version, compatibility reasons/sources, theoretical memory fit, fit state, missing metadata,
experimental evidence and `saved: false`. No database access or prediction persistence occurs.
The parent local HTTP boundary still applies. The developer API has a separate OpenAPI document
at `/api/developer/v1/openapi.json` and interactive docs at `/api/developer/v1/docs`; existing
frontend generated types are unchanged. This is not a public hosting configuration.

## Hugging Face metadata mapping (first offline slice)

`lahl_simulation.metadata.import_hf_llama_config` accepts a caller-supplied Llama config dictionary,
repository ID and full commit SHA, with optional separately declared artifact size, format,
quantization and runtime KV dtype. The field mapping follows
[Transformers LlamaConfig v4.49.0](https://huggingface.co/docs/transformers/v4.49.0/model_doc/llama).
Missing geometry and attention variant remain unknown; config dtype is not assumed to be KV dtype.
The function does not fetch a config or verify revision, model license, or artifact identity.
Remote metadata retrieval is a later milestone; no model download or execution is performed.
