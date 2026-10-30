"""Synthetic analytical responses for UI tests; these are not benchmark records."""

import json
from pathlib import Path
from uuid import UUID

from lahl_catalog import load_examples
from lahl_simulation import SimulationRequest, estimate

root = Path(__file__).resolve().parents[1]
payload = [
    {
        "prediction_id": str(UUID(int=index + 1)),
        "result": estimate(SimulationRequest.model_validate(example["request"])).model_dump(
            mode="json"
        ),
    }
    for index, example in enumerate(load_examples()[:2])
]
target = root / "apps/web/tests/fixtures/predictions.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(payload, indent=2) + "\n")
