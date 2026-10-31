"""Export the current local contract; retain the historical M1 schema unchanged."""

import json
from pathlib import Path

from lahl_benchmark_schema import LocalReport

target = Path(__file__).resolve().parents[1] / "docs/benchmark-agent-m2-report.schema.json"
target.write_text(json.dumps(LocalReport.model_json_schema(), indent=2) + "\n", encoding="utf-8")
