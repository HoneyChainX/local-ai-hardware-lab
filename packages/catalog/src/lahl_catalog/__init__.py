"""Local-only, synthetic examples. No benchmark data or remote metadata fetching."""

import json
from importlib.resources import files


def load_examples() -> list[dict]:
    return json.loads(files(__package__).joinpath("data/examples.json").read_text())
