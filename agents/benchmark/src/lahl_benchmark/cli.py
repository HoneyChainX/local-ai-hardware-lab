"""M1 CLI: no probing, runtime execution, network access, or uploader."""

import argparse
import json
import sys

from lahl_benchmark_schema import CapabilityReport, RunSettings

from .controller import ConsentError, RunController
from .private import PrivateRunSpec
from .reporting import ReportError, export_report, preview, read_report


class ArgumentsError(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default may print private arguments or values.
        raise ArgumentsError("invalid_arguments")


def private_plan(spec: PrivateRunSpec) -> str:
    """Local terminal only. Escaped paths are intentionally private, never a report."""
    return (
        "PRIVATE LOCAL PLAN — do not share this view.\n"
        f"Executable: {json.dumps(spec.executable, ensure_ascii=True)}\n"
        f"Model: {json.dumps(spec.model, ensure_ascii=True)}\n"
        f"Settings: {spec.settings.model_dump_json()}\n"
        f"Limits (seconds): startup={spec.limits.startup_seconds}, "
        f"request={spec.limits.request_seconds}, session={spec.limits.session_seconds}, "
        f"shutdown={spec.limits.shutdown_seconds}.\n"
        "A future adapter will use CPU/RAM and possibly GPU memory/power for up to three trials.\n"
        "M1 adapter: unavailable; no executable/model is opened or run.\n"
        "No upload, downloads, telemetry, or system changes. "
        "Run approval grants no upload permission."
    )


def confirm_run(spec: PrivateRunSpec, *, stdin=None, stdout=None) -> bool:
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    if not stdin.isatty() or not stdout.isatty():
        return False
    stdout.write(private_plan(spec) + "\nType RUN to approve this plan once, or Enter to decline: ")
    stdout.flush()
    # A bounded exact affirmative from the live local terminal; no --yes/env grant.
    return stdin.readline(32) == "RUN\n"


def _parser() -> Parser:
    parser = Parser(
        prog="lahl-benchmark", description="Offline benchmark core (M1); measurement starts in M2."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "capabilities", help="Static capabilities; does not probe hardware or binaries"
    )
    for name in ("plan", "run"):
        command = commands.add_parser(name)
        command.add_argument("--executable", required=True)
        command.add_argument("--model", required=True)
        command.add_argument(
            "--backend", choices=("cpu", "cuda", "hip", "vulkan", "metal"), default="cpu"
        )
        command.add_argument("--trials", type=int, default=3)
        if name == "run":
            command.add_argument("--output", help="Optional new local report file (no overwrite)")
    for name in ("preview", "export"):
        command = commands.add_parser(name)
        command.add_argument("report")
        if name == "export":
            command.add_argument("--output", required=True)
    commands.add_parser("upload", help="Disabled in M1; never makes a network request")
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        if args.command == "capabilities":
            print(CapabilityReport().model_dump_json())
        elif args.command == "upload":
            print("upload_disabled_m1", file=sys.stderr)
            return 2
        elif args.command in {"plan", "run"}:
            spec = PrivateRunSpec(
                args.executable,
                args.model,
                RunSettings(backend=args.backend, trials=args.trials),
            )
            if args.command == "plan":
                print(private_plan(spec))
                return 0
            if not confirm_run(spec):
                raise ConsentError("execution_not_approved")
            controller = RunController()
            report = controller.run(spec, controller.approve(spec, confirmed=True))
            if args.output:
                export_report(report, args.output)
            print(preview(report))
            return 3  # Unsupported is not a successful benchmark.
        else:
            report = read_report(args.report)
            if args.command == "preview":
                print(preview(report))
            else:
                export_report(report, args.output)
                print("local_report_exported; upload_disabled_m1")
        return 0
    except (ConsentError, ReportError, ArgumentsError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (ValueError, OSError):
        print("invalid_local_input", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("cancelled", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
