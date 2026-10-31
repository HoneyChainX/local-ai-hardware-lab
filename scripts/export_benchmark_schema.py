"""Export the M1 local contract; this is a schema, never an example benchmark."""

import json
from pathlib import Path

from lahl_benchmark_schema import LocalReport

target = Path(__file__).resolve().parents[1] / "docs/benchmark-agent-m1-report.schema.json"
target.write_text(json.dumps(LocalReport.model_json_schema(), indent=2) + "\n", encoding="utf-8")
