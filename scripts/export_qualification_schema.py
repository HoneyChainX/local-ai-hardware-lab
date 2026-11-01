"""Export the separate M2.1 summary schema; never rewrite frozen M1/M2 schemas."""

import json
from pathlib import Path

from lahl_benchmark_schema.qualification import QualificationSummary

target = Path(__file__).resolve().parents[1] / "docs/benchmark-agent-m2.1-summary.schema.json"
target.write_text(json.dumps(QualificationSummary.model_json_schema(), indent=2) + "\n")
