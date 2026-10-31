"""Controlled real subprocess/socket tests; EVERY metric is TEST-ONLY, not a benchmark."""

import json
import time
from threading import Event, Thread

import pytest
from lahl_benchmark.controller import ConsentError, RunController
from lahl_benchmark.llama_cpp import LlamaCppAdapter
from lahl_benchmark.private import Limits, prepare_local_spec
from lahl_benchmark.reporting import ReportError, sanitized_bytes
from lahl_benchmark.rss import LinuxRssProvider
from lahl_benchmark_schema import MetricId, RunSettings


def setup(runtime_files, *, mode="ok", trials=1, limits=None, audit=None):
    binary, model = runtime_files
    model.write_bytes(
        b"GGUF"
        + json.dumps({"mode": mode, "audit": None if audit is None else str(audit)}).encode()
    )
    spec = prepare_local_spec(
        str(binary),
        str(model),
        RunSettings(trials=trials),
        limits
        or Limits(startup_seconds=3, request_seconds=3, session_seconds=10, shutdown_seconds=0.1),
    )
    adapter = LlamaCppAdapter()
    adapter.test_only = True  # Fixture counters must NEVER be labeled as observed data.
    controller = RunController(
        adapter, (LinuxRssProvider(),), local_cpu_profile=True, test_only=True
    )
    return controller, spec, adapter


def run(controller, spec, **kwargs):
    return controller.run(spec, controller.approve(spec, confirmed=True), **kwargs)


def assert_gone(pid):
    from lahl_benchmark.linux import process_state

    until = time.monotonic() + 3
    while time.monotonic() < until:
        try:
            if process_state(pid)[0] == "Z":
                return
        except FileNotFoundError:
            return
        time.sleep(0.02)
    pytest.fail("owned test process survived cleanup")


def test_real_adapter_fixture_three_fresh_processes_and_privacy(runtime_files, tmp_path):
    audit = tmp_path / "private-process-audit"
    controller, spec, adapter = setup(runtime_files, trials=3, audit=audit)
    report = run(controller, spec)
    assert report.outcome == "completed", report.model_dump_json()
    assert len(set(audit.read_text().splitlines())) == 3
    assert report.test_only and report.evidence == "none"
    assert report.protocol_id == "llama_cpp_local_cpu_v1"
    for trial in report.trials:
        assert trial.runtime.effective_context_tokens == 4096
        assert trial.runtime.effective_output_limit == 128
        assert trial.runtime.effective_batch_tokens is None
        metrics = {item.metric: item for item in trial.observations}
        assert metrics[MetricId.PROMPT_RATE].value == 5120  # SIMULATED wire counter.
        assert metrics[MetricId.GENERATION_RATE].value == 127  # SIMULATED wire counter.
        assert metrics[MetricId.TTFT].status == "valid"
        assert metrics[MetricId.RAM_RSS].value is not None
        assert metrics[MetricId.MODEL_LOAD].value is None
        assert metrics[MetricId.STARTUP].status == "valid"
        assert metrics[MetricId.GPU_PROCESS].status == "not_applicable"
    raw = report.model_dump_json()
    for secret in ("PRIVATE", "SECRET", str(spec.model), str(spec.executable), "GPU-SECRET-ID"):
        assert secret not in raw
    with pytest.raises(ReportError, match="test_report_not_exportable"):
        sanitized_bytes(report)
    for pid in audit.read_text().splitlines():
        assert_gone(int(pid))
    assert adapter._guardian is None


@pytest.mark.parametrize(
    "mode,reason",
    [
        ("wrong_version", "unsupported_runtime"),
        ("context_mismatch", "protocol_mismatch"),
        ("cached", "protocol_mismatch"),
        ("early_eos", "protocol_mismatch"),
        ("interrupted", "protocol_mismatch"),
        ("crash", "runtime_exited"),
    ],
)
def test_unsupported_and_malformed_runtime_stops_without_retry(
    runtime_files, tmp_path, mode, reason
):
    audit = tmp_path / "audit"
    controller, spec, _ = setup(runtime_files, mode=mode, trials=3, audit=audit)
    report = run(controller, spec)
    assert report.outcome == "failed" and len(report.trials) == 1
    assert report.reason == reason
    if mode == "cached":
        assert report.trials[0].runtime_counters.cache_n == 1
    assert not any(m.status == "valid" for m in report.trials[0].observations)
    for pid in audit.read_text().splitlines():
        assert_gone(int(pid))


def test_missing_token_events_does_not_invent_ttft(runtime_files):
    controller, spec, _ = setup(runtime_files, mode="no_tokens")
    report = run(controller, spec)
    assert report.outcome == "completed"
    values = {m.metric: m for m in report.trials[0].observations}
    assert values[MetricId.TTFT].value is None
    assert values[MetricId.GENERATION_RATE].status == "valid"


@pytest.mark.parametrize(
    "mode,phase",
    [
        ("startup_hang", "startup"),
        ("unready", "startup"),
        ("request_hang", "request"),
        ("dribble", "request"),
        ("children", "request"),
        ("request_hang", "session"),
    ],
)
def test_hard_deadline_kills_owned_tree_even_ignoring_term(runtime_files, tmp_path, mode, phase):
    audit = tmp_path / "audit"
    limits = Limits(
        startup_seconds=0.7 if phase == "startup" else 3,
        request_seconds=3 if phase == "session" else 0.3,
        session_seconds=0.7 if phase == "session" else 5,
        shutdown_seconds=0.1,
    )
    controller, spec, _ = setup(runtime_files, mode=mode, limits=limits, audit=audit)
    began = time.monotonic()
    report = run(controller, spec)
    assert report.outcome == "timed_out", report.reason
    assert time.monotonic() - began < 4
    for pid in audit.read_text().splitlines():
        assert_gone(int(pid))


def test_cancellation_cleans_up_without_upload(runtime_files, tmp_path):
    audit = tmp_path / "audit"
    controller, spec, _ = setup(runtime_files, mode="request_hang", audit=audit)
    cancelled = Event()

    def cancel():
        until = time.monotonic() + 3
        while not audit.exists() and time.monotonic() < until:
            time.sleep(0.01)
        cancelled.set()

    thread = Thread(target=cancel)
    thread.start()
    report = run(controller, spec, cancelled=cancelled)
    thread.join(4)
    assert report.outcome == "cancelled"
    for pid in audit.read_text().splitlines():
        assert_gone(int(pid))


def test_changed_artifact_invalidates_approved_execution(runtime_files, tmp_path):
    audit = tmp_path / "audit"
    controller, spec, _ = setup(runtime_files, audit=audit)
    approval = controller.approve(spec, confirmed=True)
    with open(spec.model, "ab") as handle:
        handle.write(b"changed")
    report = controller.run(spec, approval)
    assert report.outcome == "failed" and report.reason == "plan_changed"
    assert not audit.exists()
    with pytest.raises(ConsentError):
        controller.run(spec, approval)


def test_no_probe_or_execution_before_consent(runtime_files, tmp_path):
    audit = tmp_path / "audit"
    controller, spec, _ = setup(runtime_files, audit=audit)
    with pytest.raises(ConsentError):
        controller.run(spec, None)
    assert not audit.exists()


def test_inherited_runtime_override_rejected(runtime_files, tmp_path, monkeypatch):
    audit = tmp_path / "audit"
    controller, spec, _ = setup(runtime_files, audit=audit)
    monkeypatch.setenv("LLAMA_ARG_MODEL_URL", "https://should-never-be-contacted.invalid/private")
    report = run(controller, spec)
    assert report.reason == "unsafe_environment"
    assert not audit.exists()


def test_guardian_deadline_does_not_require_parent_polling(runtime_files, tmp_path):
    from lahl_benchmark.process import Guardian
    from lahl_benchmark.providers import Control

    audit = tmp_path / "audit"
    _, spec, _ = setup(runtime_files, mode="children", audit=audit)
    session = Control(Event(), time.perf_counter_ns() + 5_000_000_000)
    guardian = Guardian(spec, session, "TEST_ONLY_SESSION_KEY")
    try:
        until = time.monotonic() + 2
        while (
            not audit.exists() or len(audit.read_text().splitlines()) < 2
        ) and time.monotonic() < until:
            time.sleep(0.01)
        guardian.phase(session.bounded(0.15))
        time.sleep(0.4)  # No parent checkpoint, HTTP I/O, or cooperative adapter work.
        for pid in audit.read_text().splitlines():
            assert_gone(int(pid))
    finally:
        guardian.close()


def test_parent_control_pipe_eof_kills_runtime_without_graceful_cooperation(runtime_files):
    from lahl_benchmark.process import Guardian
    from lahl_benchmark.providers import Control

    _, spec, _ = setup(runtime_files, mode="ignore_term")
    guardian = Guardian(
        spec, Control(Event(), time.perf_counter_ns() + 5_000_000_000), "TEST_ONLY_KEY"
    )
    try:
        pid = guardian.owned.pid
        guardian._process.stdin.close()  # Same EOF the worker observes after parent SIGKILL.
        assert_gone(pid)
    finally:
        guardian.close()


def test_actual_parent_sigkill_leaves_no_owned_runtime(runtime_files):
    import subprocess
    import sys

    _, spec, _ = setup(runtime_files, mode="ignore_term")
    code = """
import sys,time
from threading import Event
from lahl_benchmark.private import prepare_local_spec,Limits
from lahl_benchmark_schema import RunSettings
from lahl_benchmark.providers import Control
from lahl_benchmark.process import Guardian
spec=prepare_local_spec(sys.argv[1],sys.argv[2],RunSettings(),Limits())
guardian=Guardian(spec,Control(Event(),time.perf_counter_ns()+30_000_000_000),'TEST_ONLY_KEY')
print(guardian.owned.pid,flush=True)
time.sleep(30)
"""
    parent = subprocess.Popen(
        [sys.executable, "-I", "-c", code, spec.executable, spec.model],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    try:
        import select

        assert select.select([parent.stdout], [], [], 5)[0]
        pid = int(parent.stdout.readline())
        parent.kill()
        parent.wait(timeout=3)
        assert_gone(pid)
    finally:
        if parent.poll() is None:
            parent.kill()
            parent.wait(timeout=3)
        parent.stdout.close()


def test_normal_cleanup_escalates_for_sigterm_ignoring_runtime(runtime_files, tmp_path):
    audit = tmp_path / "audit"
    controller, spec, _ = setup(runtime_files, mode="ignore_term", audit=audit)
    report = run(controller, spec)
    assert report.outcome == "completed"
    for pid in audit.read_text().splitlines():
        assert_gone(int(pid))
