"""Local JSON CLI; metadata retrieval requires explicit network opt-in."""

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError

from .decisions import ConfigurationCandidates, ModelCandidates, optimize, recommend
from .discovery import discover_hardware
from .economics import energy_cost
from .estimator import estimate
from .integrations import fetch_hf_llama_config
from .metadata import MetadataImport
from .passport import build_passport
from .schemas import CompareRequest, SimulationRequest
from .sdk import assess_compatibility, compare
from .value import CostScenario, ownership_cost

MAX_JSON_BYTES = 256 * 1024


def _read(path: str) -> bytes:
    if path == "-":
        data = sys.stdin.buffer.read(MAX_JSON_BYTES + 1)
    else:
        with Path(path).open("rb") as stream:
            data = stream.read(MAX_JSON_BYTES + 1)
    if len(data) > MAX_JSON_BYTES:
        raise ValueError("input exceeds 256 KiB")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lahl_simulation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in (
        "estimate",
        "compare",
        "compatibility",
        "recommend",
        "optimize",
        "cost",
        "passport",
        "import-model",
    ):
        subparsers.add_parser(command).add_argument("input", help="JSON file or - for stdin")
    hf = subparsers.add_parser("hf-config")
    hf.add_argument("repo_id")
    hf.add_argument("revision")
    hf.add_argument("--allow-network", action="store_true", required=True)
    discovery = subparsers.add_parser("discover")
    discovery.add_argument("--consent", action="store_true", required=True)
    discovery.add_argument("--graphics", action="store_true")
    energy = subparsers.add_parser("energy")
    energy.add_argument("--watts", required=True)
    energy.add_argument("--hours", required=True)
    energy.add_argument("--tariff", required=True)
    energy.add_argument("--currency", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "estimate":
            request = SimulationRequest.model_validate_json(_read(args.input))
            result = estimate(request).model_dump(mode="json")
        elif args.command == "compare":
            comparison = CompareRequest.model_validate_json(_read(args.input))
            result = [item.model_dump(mode="json") for item in compare(comparison)]
        elif args.command == "compatibility":
            request = SimulationRequest.model_validate_json(_read(args.input))
            result = assess_compatibility(request).model_dump(mode="json")
        elif args.command == "passport":
            request = SimulationRequest.model_validate_json(_read(args.input))
            result = build_passport(request).model_dump(mode="json")
        elif args.command == "recommend":
            models = ModelCandidates.model_validate_json(_read(args.input))
            result = [item.model_dump(mode="json") for item in recommend(models)]
        elif args.command == "optimize":
            configurations = ConfigurationCandidates.model_validate_json(_read(args.input))
            result = [item.model_dump(mode="json") for item in optimize(configurations)]
        elif args.command == "cost":
            scenario = CostScenario.model_validate_json(_read(args.input))
            result = ownership_cost(scenario).model_dump(mode="json")
        elif args.command == "import-model":
            metadata = MetadataImport.model_validate_json(_read(args.input))
            result = metadata.to_model().model_dump(mode="json")
        elif args.command == "hf-config":
            model = fetch_hf_llama_config(
                args.repo_id, args.revision, allow_network=args.allow_network
            )
            result = model.model_dump(mode="json")
        elif args.command == "discover":
            result = discover_hardware(
                consent=args.consent, include_graphics=args.graphics
            ).model_dump(mode="json")
        else:
            cost = energy_cost(
                average_watts=Decimal(args.watts),
                hours=Decimal(args.hours),
                tariff_per_kwh=Decimal(args.tariff),
                currency=args.currency,
            )
            result = {
                "energy_kwh": str(cost.energy_kwh),
                "cost": str(cost.cost),
                "currency": cost.currency,
                "evidence": "caller_supplied_scenario",
            }
    except (OSError, ValidationError, ValueError, InvalidOperation):
        print("Invalid or unreadable input; check the documented schema.", file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
