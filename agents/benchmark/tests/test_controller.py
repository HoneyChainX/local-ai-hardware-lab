"""TEST DOUBLES ONLY: numerical values below are not benchmark observations."""

from dataclasses import replace
from threading import Event, Thread

import pytest
from lahl_benchmark import controller as module
from lahl_benchmark.controller import ConsentError, RunController
from lahl_benchmark.private import Limits, PrivateRunSpec
from lahl_benchmark.providers import Control, OwnedRuntime, Stopped, TrialCapture
from lahl_benchmark.reporting import ReportError, sanitized_bytes
from lahl_benchmark_schema import MetricId, MetricObservation, RunSettings, Sampling
from lahl_benchmark_schema.models import ClockMetadata

CANARY = "PRIVATE_SECRET_6dbb64"


class Clock:
    now = 0

    def __call__(self):
        return self.now


def timing():
    return MetricObservation(
        metric=MetricId.TTFT,
        status="valid",
        value=12.5,
        unit="ms",
        scope="client_loopback",
        method="monotonic_token_event",
        source="test_double",
        clock=ClockMetadata(resolution_ms=0.01),
    )


def memory():
    return MetricObservation(
        metric=MetricId.RAM_RSS,
        status="valid",
        value=4096,
        unit="bytes",
        scope="runtime_root_process",
        method="process_rss",
        source="test_double",
        sampling=Sampling(
            samples=2,
            requested_interval_ms=100,
            maximum_gap_ms=100,
            window_start_ms=0,
            window_end_ms=100,
        ),
        quality_flags=("sampled_maximum",),
    )


class Adapter:
    available = True
    test_only = True
    metrics = (MetricId.TTFT,)

    def __init__(self, action=None):
        self.calls = []
        self.action = action

    def run_trial(self, spec, control, on_started):
        self.calls.append("run")
        on_started(OwnedRuntime(pid=12345, creation_identity=123, device_locator=CANARY))
        if self.action:
            self.action(control)
        return TrialCapture((timing(),), spec.settings)

    def cleanup(self, control):
        control.checkpoint()
        self.calls.append("cleanup")


class Provider:
    test_only = True
    metrics = (MetricId.RAM_RSS,)

    def __init__(self, fail=None):
        self.calls = []
        self.fail = fail

    def start(self, owned, spec, control):
        self.calls.append("start")
        assert CANARY not in repr(owned) and str(owned.pid) not in repr(owned)
        if self.fail == "start":
            raise RuntimeError(CANARY)

    def stop(self, control):
        self.calls.append("stop")
        if self.fail == "stop":
            raise RuntimeError(CANARY)
        return (memory(),)

    def close(self, control):
        self.calls.append("close")
        if self.fail == "close":
            raise RuntimeError(CANARY)


@pytest.fixture
def spec():
    return PrivateRunSpec(
        f"/home/{CANARY}/runtime", f"/private/{CANARY}.gguf", device_locator=f"GPU-{CANARY}"
    )


def execute(controller, spec, **kwargs):
    return controller.run(spec, controller.approve(spec, confirmed=True), **kwargs)


def test_no_execution_without_explicit_consent(spec):
    adapter = Adapter()
    controller = RunController(adapter)
    for affirmative in (False, None, 1, "yes"):
        with pytest.raises(ConsentError, match="execution_not_approved"):
            controller.approve(spec, confirmed=affirmative)
    with pytest.raises(ConsentError):
        controller.run(spec, None)
    assert adapter.calls == []


def test_consent_is_one_use_and_controller_bound(spec):
    adapter = Adapter()
    first, other = RunController(adapter), RunController(adapter)
    approval = first.approve(spec, confirmed=True)
    with pytest.raises(ConsentError):
        other.run(spec, approval)
    first.run(spec, approval)
    with pytest.raises(ConsentError):
        first.run(spec, approval)
    assert adapter.calls == ["run", "cleanup"] * 3


@pytest.mark.parametrize(
    "change",
    [
        {"model": "/another/model"},
        {"executable": "/another/bin"},
        {"device_locator": "other"},
        {"settings": RunSettings(trials=1)},
        {"limits": Limits(session_seconds=100)},
    ],
)
def test_every_plan_change_invalidates_consent(spec, change):
    adapter = Adapter()
    controller = RunController(adapter)
    approval = controller.approve(spec, confirmed=True)
    with pytest.raises(ConsentError):
        controller.run(replace(spec, **change), approval)
    with pytest.raises(ConsentError):
        controller.run(spec, approval)  # mismatch consumes the token as well
    assert adapter.calls == []


def test_approval_expires_and_reapproval_revokes_previous(spec):
    clock = Clock()
    controller = RunController(Adapter(), clock=clock)
    first = controller.approve(spec, confirmed=True)
    second = controller.approve(spec, confirmed=True)
    with pytest.raises(ConsentError):
        controller.run(spec, first)
    clock.now = int(spec.limits.approval_seconds * 1e9)
    with pytest.raises(ConsentError):
        controller.run(spec, second)


def test_decline_revokes_pending_approval(spec):
    controller = RunController(Adapter())
    approval = controller.approve(spec, confirmed=True)
    with pytest.raises(ConsentError):
        controller.approve(spec, confirmed=False)
    with pytest.raises(ConsentError):
        controller.run(spec, approval)


def test_default_adapter_is_honestly_not_run(spec):
    report = execute(RunController(), spec)
    assert report.outcome == "not_run"
    assert report.reason == "adapter_not_implemented"
    assert report.evidence == "none"
    assert report.trials == ()
    assert CANARY not in sanitized_bytes(report).decode()
    assert "private" in repr(spec) and CANARY not in repr(spec)


def test_three_trials_all_metrics_independent_and_test_only(spec):
    adapter, provider = Adapter(), Provider()
    report = execute(RunController(adapter, (provider,)), spec)
    assert report.outcome == "completed"
    assert len(report.trials) == 3
    assert report.test_only and report.evidence == "none"
    for trial in report.trials:
        assert len(trial.observations) == len(MetricId)
        assert trial.effective_settings == spec.settings
        assert [m.status for m in trial.observations].count("valid") == 2
        assert all(m.source == "test_double" for m in trial.observations if m.value is not None)
    with pytest.raises(ReportError, match="test_report_not_exportable"):
        sanitized_bytes(report)


@pytest.mark.parametrize("failure", ["start", "stop"])
def test_provider_failure_preserves_runtime_metrics_and_cleans_up(spec, failure):
    provider = Provider(failure)
    report = execute(RunController(Adapter(), (provider,)), spec)
    assert report.outcome == "completed"
    assert "provider_failed" in report.quality_flags
    for trial in report.trials:
        by_id = {m.metric: m for m in trial.observations}
        assert by_id[MetricId.TTFT].status == "valid"
        assert by_id[MetricId.RAM_RSS].value is None
        assert by_id[MetricId.RAM_RSS].reason == "provider_failed"
    assert provider.calls == ["start", "stop", "close"] * 3
    assert CANARY not in report.model_dump_json()


def test_runtime_failure_has_no_retry_and_retains_partial_memory(spec):
    def fail(control):
        raise RuntimeError(CANARY)

    adapter, provider = Adapter(fail), Provider()
    report = execute(RunController(adapter, (provider,)), spec)
    assert report.outcome == "failed" and len(report.trials) == 1
    assert adapter.calls == ["run", "cleanup"]
    assert provider.calls == ["start", "stop", "close"]
    observation = next(m for m in report.trials[0].observations if m.metric == MetricId.RAM_RSS)
    assert observation.status == "incomplete" and observation.value == 4096
    assert "incomplete_window" in observation.quality_flags
    assert CANARY not in report.model_dump_json()


@pytest.mark.parametrize("early", [True, False])
def test_cancel_always_cleans_owned_resources(spec, early):
    cancelled = Event()
    if early:
        cancelled.set()
    adapter = Adapter(lambda control: cancelled.set())
    provider = Provider()
    report = execute(RunController(adapter, (provider,)), spec, cancelled=cancelled)
    assert report.outcome == "cancelled" and len(report.trials) == 1
    assert adapter.calls[-1] == "cleanup"
    assert not any(m.status == "valid" for m in report.trials[0].observations)


def test_deadline_marks_observations_partial_and_stops(spec):
    clock = Clock()

    def exceed(control):
        clock.now = control.deadline_ns

    report = execute(RunController(Adapter(exceed), clock=clock), spec)
    assert report.outcome == "timed_out"
    assert report.reason == "deadline_exceeded"
    assert len(report.trials) == 1
    assert report.trials[0].observations[0].status == "incomplete"


def test_cleanup_failure_stops_trials_and_is_visible(spec):
    provider = Provider("close")
    report = execute(RunController(Adapter(), (provider,)), spec)
    assert report.outcome == "failed" and len(report.trials) == 1
    assert "cleanup_failed" in report.quality_flags
    assert CANARY not in report.model_dump_json()


def test_metric_registration_and_raw_provider_data_fail_closed(spec):
    with pytest.raises(ValueError, match="invalid_metric_registration"):
        RunController(Adapter(), (Adapter(),))
    adapter = Adapter()

    def capture(spec, control, on_started):
        on_started(OwnedRuntime(pid=12345, creation_identity=123))
        return TrialCapture(({"logs": CANARY},))

    adapter.run_trial = capture
    report = execute(RunController(adapter), spec)
    assert report.outcome == "failed"
    assert CANARY not in report.model_dump_json()


def test_concurrent_consumption_runs_at_most_once(spec):
    entered, release = Event(), Event()
    errors = []

    def hold(control):
        entered.set()
        assert release.wait(5)

    controller = RunController(Adapter(hold))
    approval = controller.approve(spec, confirmed=True)

    def run():
        try:
            controller.run(spec, approval)
        except ConsentError:
            errors.append("refused")

    thread = Thread(target=run)
    thread.start()
    try:
        assert entered.wait(5)
        run()
        with pytest.raises(ConsentError, match="run_already_active"):
            controller.approve(spec, confirmed=True)
    finally:
        release.set()
        thread.join(5)
    assert errors == ["refused"]
    assert not thread.is_alive()


def test_injected_clock_or_test_provider_cannot_generate_exportable_evidence(spec, monkeypatch):
    adapter = Adapter()
    adapter.test_only = False

    def capture(spec, control, on_started):
        on_started(OwnedRuntime(pid=12345, creation_identity=123))
        return TrialCapture((timing().model_copy(update={"source": "observed"}),), spec.settings)

    adapter.run_trial = capture
    report = execute(RunController(adapter, clock=Clock()), spec)
    assert report.test_only
    assert report.trials[0].observations[0].source == "test_double"
    assert report.evidence == "none"


@pytest.mark.parametrize(
    "value", ["", "https://private/model", "//server/model", "\\\\server\\model", "a\nb", "a\x1bb"]
)
def test_remote_or_control_paths_rejected_without_opening_files(value):
    with pytest.raises(ValueError, match="invalid_local_path"):
        PrivateRunSpec(value, "model")


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf"), True, 3601])
def test_limits_bounded(value):
    with pytest.raises(ValueError):
        Limits(session_seconds=value)


def test_controller_never_measures_with_its_control_clock(spec, monkeypatch):
    # Controller clock readings cannot be mislabeled actual runtime measurements.
    clock = Clock()
    report = execute(module.RunController(clock=clock), spec)
    assert report.evidence == "none" and report.trials == ()


def test_phase_sub_budget_is_capped_by_session_and_obeys_cancellation():
    clock, cancelled = Clock(), Event()
    control = Control(cancelled, 10_000_000_000, clock)
    assert control.bounded(2).deadline_ns == 2_000_000_000
    assert control.bounded(20).deadline_ns == control.deadline_ns
    clock.now = 2_000_000_000
    with pytest.raises(Stopped, match="deadline_exceeded"):
        Control(cancelled, 2_000_000_000, clock).checkpoint()
    cancelled.set()
    with pytest.raises(Stopped, match="cancelled"):
        control.bounded(1)


def test_no_observations_is_failure_never_zero_throughput(spec):
    adapter = Adapter()

    def capture(spec, control, on_started):
        on_started(OwnedRuntime(pid=12345, creation_identity=123))
        return TrialCapture((), spec.settings)

    adapter.run_trial = capture
    report = execute(RunController(adapter), spec)
    assert report.outcome == "failed" and report.reason == "no_observations"
    assert len(report.trials) == 1
    assert all(m.value is None for m in report.trials[0].observations)


@pytest.mark.parametrize("bad_reason", [CANARY, "cancelled", None])
def test_invalid_capture_reason_cannot_escape_as_private_exception(spec, bad_reason):
    adapter = Adapter()

    def capture(spec, control, on_started):
        on_started(OwnedRuntime(pid=12345, creation_identity=123))
        return TrialCapture((timing(),), spec.settings, "failed", bad_reason)

    adapter.run_trial = capture
    report = execute(RunController(adapter), spec)
    assert report.outcome == "failed"
    assert CANARY not in report.model_dump_json()


def test_duplicate_owned_start_notification_fails_and_closes_once(spec):
    adapter, provider = Adapter(), Provider()

    def capture(spec, control, on_started):
        for _ in range(2):
            on_started(OwnedRuntime(pid=12345, creation_identity=123))
        return TrialCapture((timing(),))

    adapter.run_trial = capture
    report = execute(RunController(adapter, (provider,)), spec)
    assert report.outcome == "failed"
    assert provider.calls == ["start", "stop", "close"]


def test_late_failure_preserves_all_attempts_and_no_automatic_retry(spec):
    attempts = []

    def fail_second(control):
        attempts.append(1)
        if len(attempts) == 2:
            raise RuntimeError(CANARY)

    report = execute(RunController(Adapter(fail_second)), spec)
    assert [t.outcome for t in report.trials] == ["completed", "failed"]
    assert [t.index for t in report.trials] == [1, 2]
    assert report.outcome == "failed" and len(attempts) == 2


def test_adapter_cleanup_failure_is_reported_without_private_text(spec):
    adapter = Adapter()

    def fail(control):
        raise RuntimeError(CANARY)

    adapter.cleanup = fail
    report = execute(RunController(adapter), spec)
    assert report.outcome == "failed" and len(report.trials) == 1
    assert report.quality_flags == ("cleanup_failed",)
    assert CANARY not in report.model_dump_json()
