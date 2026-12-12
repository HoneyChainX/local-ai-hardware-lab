"""Offline-first CLI; real CPU runs require explicit --adapter and one-use consent."""

import argparse
import json
import signal
import sys
from contextlib import contextmanager
from threading import Event

from lahl_benchmark_schema import CapabilityReport, RunSettings

from .controller import ConsentError, RunController
from .local_index import LocalReportIndex
from .private import Limits, PrivateRunSpec, prepare_local_spec
from .reporting import ReportError, export_report, preview, read_report, sanitized_bytes


class ArgumentsError(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default may print private arguments or values.
        raise ArgumentsError("invalid_arguments")


def private_plan(spec: PrivateRunSpec) -> str:
    """Local terminal only. Escaped paths are intentionally private, never a report."""
    execution = (
        (
            "CPU llama.cpp v0.8.0 local-only profile; three fresh processes by default.\n"
            "Fixed profile: one CPU thread for prompt/decode, CPU f16 KV, "
            "GPU layers=0, fit/warmup off.\n"
            "The selected binary is trusted code. The agent is not an OS/network sandbox.\n"
            "No public-model match: model identity withheld; real-device qualification pending.\n"
            f"Cleanup: {spec.limits.shutdown_seconds} s graceful shutdown, then SIGKILL; "
            f"up to {spec.limits.reap_seconds} s to reap after termination.\n"
        )
        if spec.adapter == "llama_cpp_v080_cpu"
        else ("M1 adapter: unavailable; no executable/model is opened or run.\n")
    )
    return (
        "PRIVATE LOCAL PLAN — do not share this view.\n"
        f"Executable: {json.dumps(spec.executable, ensure_ascii=True)}\n"
        f"Model: {json.dumps(spec.model, ensure_ascii=True)}\n"
        f"Settings: {spec.settings.model_dump_json()}\n"
        f"Limits (seconds): startup={spec.limits.startup_seconds}, "
        f"request={spec.limits.request_seconds}, session={spec.limits.session_seconds}, "
        f"shutdown={spec.limits.shutdown_seconds}.\n"
        "An approved measurement uses CPU/RAM and power for the displayed trials and limits.\n"
        + execution
        + "No upload, downloads, telemetry, or system changes. "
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
        prog="lahl-benchmark",
        description="Offline core; opt into local CPU measurement with --adapter llama-cpp.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    capability = commands.add_parser(
        "capabilities", help="Static capabilities; does not probe hardware or binaries"
    )
    capability.add_argument("--adapter", choices=("offline", "llama-cpp"), default="offline")
    for name in ("plan", "run"):
        command = commands.add_parser(name)
        command.add_argument("--executable", required=True)
        command.add_argument("--model", required=True)
        command.add_argument(
            "--backend", choices=("cpu", "cuda", "hip", "vulkan", "metal"), default="cpu"
        )
        command.add_argument("--trials", type=int, default=3)
        command.add_argument("--adapter", choices=("offline", "llama-cpp"), default="offline")
        command.add_argument("--startup-timeout", type=float, default=120)
        command.add_argument("--request-timeout", type=float, default=180)
        command.add_argument("--session-timeout", type=float, default=900)
        command.add_argument("--shutdown-timeout", type=float, default=5)
        if name == "run":
            command.add_argument("--output", help="Optional new local report file (no overwrite)")
    for name in ("preview", "export"):
        command = commands.add_parser(name)
        command.add_argument("report")
        if name == "export":
            command.add_argument("--output", required=True)
    explore = commands.add_parser("explore", help="Count explicitly selected local reports")
    explore.add_argument("reports", nargs="+")
    explore.add_argument("--consent", action="store_true", required=True)
    commands.add_parser("upload", help="Disabled in M1; never makes a network request")
    return parser


@contextmanager
def cancellation_signals(cancelled):
    previous = {}
    received = []

    def stop(signum, frame):
        received.append(signum)
        cancelled.set()

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, stop)
        yield received
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        if args.command == "capabilities":
            if args.adapter == "offline":
                print(CapabilityReport().model_dump_json())
            else:
                print(
                    json.dumps(
                        {
                            "adapter": "llama_cpp_v080_cpu",
                            "implementation": "available",
                            "platform": "linux",
                            "current_platform_supported": sys.platform == "linux",
                            "qualification": "pending",
                            "uploads_enabled": False,
                            "native_model_load_duration": "unavailable",
                        }
                    )
                )
        elif args.command == "upload":
            print("upload_disabled_m1", file=sys.stderr)
            return 2
        elif args.command == "explore":
            if len(args.reports) > 100:
                raise ReportError("too_many_reports")
            with LocalReportIndex() as index:
                for path in args.reports:
                    report = read_report(path)
                    index.add(sanitized_bytes(report), consent=args.consent)
                print(json.dumps({"scope": "local_unverified", "counts": index.counts()}))
        elif args.command in {"plan", "run"}:
            settings = RunSettings(backend=args.backend, trials=args.trials)
            limits = Limits(
                args.startup_timeout,
                args.request_timeout,
                args.session_timeout,
                args.shutdown_timeout,
            )
            spec = (
                prepare_local_spec(args.executable, args.model, settings, limits)
                if args.adapter == "llama-cpp"
                else PrivateRunSpec(args.executable, args.model, settings, limits)
            )
            if args.command == "plan":
                print(private_plan(spec))
                return 0
            if not confirm_run(spec):
                raise ConsentError("execution_not_approved")
            if args.adapter == "llama-cpp":
                from .llama_cpp import LlamaCppAdapter
                from .rss import LinuxRssProvider

                controller = RunController(
                    LlamaCppAdapter(), (LinuxRssProvider(),), local_cpu_profile=True
                )
            else:
                controller = RunController()
            cancelled = Event()
            with cancellation_signals(cancelled) as received:
                report = controller.run(
                    spec, controller.approve(spec, confirmed=True), cancelled=cancelled
                )
            if args.output:
                export_report(report, args.output)
            print(preview(report))
            if received:
                return 128 + received[0]
            return 0 if report.outcome == "completed" else 3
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
