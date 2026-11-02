"""Network-isolated trusted UI. Optional closed evidence requires separate approval."""

import json
import math
import os
import platform
import re
import sys
import time
from pathlib import Path
from threading import Lock

from .acquire import file_sha
from .policy import plan, require, validate_grant


def environment_checks():
    release = platform.freedesktop_os_release()
    require(release.get("ID") == "ubuntu" and release.get("VERSION_ID") == "24.04")
    require(platform.machine() == "x86_64" and platform.system() == "Linux")
    require(len(os.sched_getaffinity(0)) >= 1)
    require(0 < time.get_clock_info("perf_counter").resolution < 0.001)
    require(os.sysconf("SC_PAGE_SIZE") > 0)
    row = Path("/proc/self/cgroup").read_text().strip().splitlines()
    require(len(row) == 1 and row[0].startswith("0::/"))
    relative = row[0][3:].lstrip("/")
    require(".." not in Path(relative).parts)
    group = Path("/sys/fs/cgroup") / relative
    limits = plan()["limits"]
    require(int((group / "memory.max").read_text()) == limits["run_memory_bytes"])
    require((group / "memory.swap.max").read_text().strip() == "0")
    quota, period = map(int, (group / "cpu.max").read_text().split())
    require(period > 0 and 0 < quota / period <= limits["run_cpu_percent"] / 100)
    require(int((group / "pids.max").read_text()) == 128)
    # Only loopback may exist in this private network namespace.
    require({item.name for item in Path("/sys/class/net").iterdir()} == {"lo"})
    kernel = re.fullmatch(r"([0-9]+)\.([0-9]+)\.([0-9]+)(?:[-+].*)?", platform.release())
    require(kernel is not None)
    # Standard-library-only so the ordinary-CI sandbox probe stays independent
    # of the installed agent/schema. Never return raw OS/kernel strings.
    return {
        "kernel": dict(zip(("major", "minor", "patch"), map(int, kernel.groups()), strict=True)),
        "python": {
            "major": sys.version_info.major,
            "minor": sys.version_info.minor,
            "patch": sys.version_info.micro,
        },
        "affinity_logical_cpus": len(os.sched_getaffinity(0)),
        "page_bytes": os.sysconf("SC_PAGE_SIZE"),
        "monotonic_resolution_ms": time.get_clock_info("perf_counter").resolution * 1000,
        "cpu_quota_us": quota,
        "cpu_period_us": period,
    }


def scientific_checks(report):
    from lahl_benchmark.llama_cpp import PIN
    from lahl_benchmark_schema import MetricId

    require(report.outcome == "completed" and len(report.trials) == plan()["limits"]["trials"])
    require(
        report.protocol_id == "llama_cpp_local_cpu_v1" and report.upload_status == "disabled_m2"
    )
    require(
        report.verification == "unverified"
        and report.comparison_eligibility == "ineligible_local_only"
    )
    require(not report.quality_flags)
    for trial in report.trials:
        require(trial.outcome == "completed" and trial.runtime is not None)
        require(trial.runtime.reference_commit == PIN)
        require(
            trial.runtime.effective_context_tokens == 4096 and trial.runtime.effective_slots == 1
        )
        require(
            trial.runtime.effective_output_limit == 128
            and trial.runtime.effective_speculation == "disabled"
        )
        require(
            trial.runtime.effective_batch_tokens is None
            and trial.runtime.effective_gpu_layers is None
        )
        require(set(trial.quality_flags) == {"partial_effective_settings", "cold_cache_unknown"})
        counters = trial.runtime_counters
        require(counters is not None and counters.prompt_n == 512 and counters.predicted_n == 128)
        require(counters.cache_n == 0 and counters.decode_steps == 127)
        metrics = {item.metric: item for item in trial.observations}
        for metric in (
            MetricId.PROMPT_RATE,
            MetricId.GENERATION_RATE,
            MetricId.TTFT,
            MetricId.STARTUP,
            MetricId.RAM_RSS,
        ):
            item = metrics[metric]
            require(item.status == "valid" and item.value is not None and math.isfinite(item.value))
        require(metrics[MetricId.PROMPT_RATE].method == "llama_cpp_native_v080")
        require(metrics[MetricId.GENERATION_RATE].method == "llama_cpp_native_v080")
        require(metrics[MetricId.TTFT].method == "monotonic_token_event")
        memory = metrics[MetricId.RAM_RSS]
        require(memory.method == "linux_proc_stat_rss" and memory.sampling is not None)
        require(
            "sampled_maximum" in memory.quality_flags
            and "incomplete_scope" not in memory.quality_flags
        )
        require(memory.sampling.samples >= 1 and memory.sampling.requested_interval_ms == 100)
        require(memory.sampling.window_start_ms <= memory.sampling.window_end_ms)
        require(memory.sampling.maximum_gap_ms >= 0 and memory.sampling.missing_samples >= 0)
        require((memory.sampling.missing_samples > 0) == ("coverage_gap" in memory.quality_flags))
        require(
            metrics[MetricId.MODEL_LOAD].status == "unavailable"
            and metrics[MetricId.MODEL_LOAD].value is None
        )
        for metric in (MetricId.GPU_PROCESS, MetricId.GPU_DEVICE, MetricId.GPU_RESOURCE):
            require(metrics[metric].status == "not_applicable" and metrics[metric].value is None)


def real_report_checks(report):
    from lahl_benchmark.reporting import sanitized_bytes

    require(report.test_only is False and report.evidence == "measured")
    require(
        all(item.source != "test_double" for trial in report.trials for item in trial.observations)
    )
    scientific_checks(report)
    sanitized_bytes(report)  # Validate in memory only. NEVER write/print/upload these bytes.


class OneUseRun:
    """Trusted UI capability after external, provenance-checked maintainer approval.

    No public CLI --yes flag, terminal simulation, persistent grant in the agent,
    or ambient environment variable can construct this authorization by itself.
    As with M1's trusted UI API, arbitrary same-process Python is not a security boundary.
    """

    def __init__(self, grant, source_sha, spec):
        require(spec.adapter == plan()["benchmark"]["adapter"])
        require(spec.settings.model_dump(mode="json") == plan()["benchmark"]["settings"])
        for key in (
            "startup_seconds",
            "request_seconds",
            "session_seconds",
            "shutdown_seconds",
            "reap_seconds",
        ):
            require(getattr(spec.limits, key) == plan()["limits"][key])
        self._grant = dict(validate_grant(grant, source_sha, grant["authorization_run_id"]))
        self._source_sha = source_sha
        self._digest = spec._approval_digest()
        self._used = False
        self._lock = Lock()

    def run(self, controller, spec):
        with self._lock:
            require(not self._used)
            self._used = True  # A mismatch/failure consumes approval too.
        validate_grant(self._grant, self._source_sha, self._grant["authorization_run_id"])
        require(self._digest == spec._approval_digest())
        return controller.run(spec, controller.approve(spec, confirmed=True))


def worker(root):
    from lahl_benchmark.controller import RunController
    from lahl_benchmark.linux import process_state
    from lahl_benchmark.llama_cpp import LlamaCppAdapter
    from lahl_benchmark.private import Limits, prepare_local_spec
    from lahl_benchmark.rss import LinuxRssProvider
    from lahl_benchmark_schema import RunSettings

    environment = environment_checks()  # Fail before opening/executing any model/runtime.
    frozen = root / "frozen"
    for name in ("authorization.json", "build.json", "llama-server", plan()["model"]["filename"]):
        status = (frozen / name).lstat()
        require(status.st_uid == 0 and not status.st_mode & 0o222)
    grant = json.loads((frozen / "authorization.json").read_bytes())
    receipt = json.loads((frozen / "build.json").read_bytes())
    require(
        set(receipt)
        == {"source_sha", "llama_commit", "binary_sha256", "model_sha256", "plan_sha256"}
    )
    from .policy import plan_digest

    require(
        receipt["plan_sha256"] == plan_digest()
        and receipt["llama_commit"] == plan()["llama_commit"]
    )
    require(file_sha(frozen / "llama-server") == receipt["binary_sha256"])
    require(
        file_sha(frozen / plan()["model"]["filename"])
        == plan()["model"]["sha256"]
        == receipt["model_sha256"]
    )
    (root / "data/work/consumed").mkdir(
        mode=0o700
    )  # Atomic local claim: this job cannot execute twice.
    limits = plan()["limits"]
    spec = prepare_local_spec(
        str(frozen / "llama-server"),
        str(frozen / plan()["model"]["filename"]),
        RunSettings(**plan()["benchmark"]["settings"]),
        Limits(
            startup_seconds=limits["startup_seconds"],
            request_seconds=limits["request_seconds"],
            session_seconds=limits["session_seconds"],
            shutdown_seconds=limits["shutdown_seconds"],
            reap_seconds=limits["reap_seconds"],
        ),
    )
    owned = []

    class ObservedAdapter(LlamaCppAdapter):
        def run_trial(self, spec, control, on_started):
            def started(process):
                owned.append(process)
                on_started(process)

            return super().run_trial(spec, control, started)

    controller = RunController(ObservedAdapter(), (LinuxRssProvider(),))
    report = OneUseRun(grant, receipt["source_sha"], spec).run(controller, spec)
    require(len(owned) == 3)
    for process in owned:
        try:
            state, identity, _ = process_state(process.pid)
            require(identity != process.creation_identity or state == "Z")
        except FileNotFoundError:
            pass
    real_report_checks(report)
    from .evidence import retain_worker_summary

    retain_worker_summary(root, grant, receipt, report, environment)
    # Only a constant pass marker; the optional summary never goes to stdout/stderr.
    (root / "data/work/status").write_bytes(b"qualification_checks_passed\n")
