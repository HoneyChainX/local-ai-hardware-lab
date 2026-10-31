"""Consent-bound offline orchestration. Default adapter cannot execute a benchmark."""

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Event, Lock
from uuid import uuid4

from lahl_benchmark_schema import (
    LocalReport,
    MetricId,
    MetricObservation,
    TrialReport,
    unavailable,
)
from lahl_benchmark_schema.models import Reason
from pydantic import TypeAdapter

from .private import PrivateRunSpec
from .providers import (
    Control,
    OwnedRuntime,
    RuntimeAdapter,
    SensorProvider,
    Stopped,
    TrialCapture,
    UnavailableAdapter,
)


class ConsentError(ValueError):
    """Never includes the private plan or a provider's error text."""


@dataclass(frozen=True, slots=True, repr=False)
class RunApproval:
    _token: bytes

    def __repr__(self):
        return "RunApproval(<private, one-use>)"


class RunController:
    def __init__(
        self,
        adapter: RuntimeAdapter | None = None,
        providers: tuple[SensorProvider, ...] = (),
        *,
        clock: Callable[[], int] = time.perf_counter_ns,
        test_only: bool = False,
        local_cpu_profile: bool = False,
    ):
        self._adapter = adapter if adapter is not None else UnavailableAdapter()
        self._providers = tuple(providers)
        self._clock = clock
        self._local_cpu_profile = local_cpu_profile or getattr(
            self._adapter, "local_cpu_profile", False
        )
        self._test_only = (
            test_only
            or clock is not time.perf_counter_ns
            or self._adapter.test_only
            or any(p.test_only for p in providers)
        )
        declared = [m for p in (self._adapter, *providers) for m in p.metrics]
        if any(not isinstance(m, MetricId) for m in declared) or len(set(declared)) != len(
            declared
        ):
            raise ValueError("invalid_metric_registration")
        self._lock = Lock()
        self._active = False
        self._approvals: dict[bytes, tuple[bytes, int]] = {}

    def approve(self, spec: PrivateRunSpec, *, confirmed: bool) -> RunApproval:
        """Call ONLY after an affirmative user action on this exact private plan.

        Not an authentication boundary against arbitrary in-process Python code.
        No default, persisted, environment-derived, or implicit consent is accepted.
        """
        if confirmed is not True:
            with self._lock:
                self._approvals.clear()
            raise ConsentError("execution_not_approved")
        with self._lock:
            if self._active:
                raise ConsentError("run_already_active")
            # At most one pending plan; changing plans revokes prior consent.
            self._approvals.clear()
            token = secrets.token_bytes(32)
            self._approvals[token] = (
                spec._approval_digest(),
                self._clock() + int(spec.limits.approval_seconds * 1e9),
            )
            return RunApproval(token)

    def run(
        self, spec: PrivateRunSpec, approval: RunApproval | None, *, cancelled: Event | None = None
    ) -> LocalReport:
        with self._lock:
            if self._active:
                raise ConsentError("run_already_active")
            record = (
                self._approvals.pop(approval._token, None)
                if isinstance(approval, RunApproval)
                else None
            )
            if record is None or record[0] != spec._approval_digest() or self._clock() >= record[1]:
                raise ConsentError("execution_not_approved")
            self._active = True
        try:
            return self._run(spec, cancelled if cancelled is not None else Event())
        finally:
            with self._lock:
                self._active = False

    def _run(self, spec: PrivateRunSpec, cancelled: Event) -> LocalReport:
        if not self._adapter.available:
            return LocalReport(
                run_id=uuid4(),
                outcome="not_run",
                reason="adapter_not_implemented",
                requested_settings=spec.settings,
                test_only=self._test_only,
            )
        session = Control(
            cancelled, self._clock() + int(spec.limits.session_seconds * 1e9), self._clock
        )
        trials = []
        flags = set()
        for index in range(1, spec.settings.trials + 1):
            observations = []
            effective = None
            runtime = None
            runtime_counters = None
            trial_flags = ()
            outcome, reason = "completed", None
            started = []
            failed_providers = set()
            notified = False

            def on_started(owned: OwnedRuntime, _started=started, _failed=failed_providers) -> None:
                nonlocal notified
                session.checkpoint()
                if notified or not isinstance(owned, OwnedRuntime):
                    raise ValueError("invalid_owned_process_notification")
                notified = True
                for provider_index, provider in enumerate(self._providers):
                    _started.append(provider)
                    try:
                        provider.start(owned, spec, session)
                        session.checkpoint()
                    except Stopped:
                        raise
                    except Exception:
                        flags.add("provider_failed")
                        _failed.add(provider_index)

            try:
                session.checkpoint()
                capture = self._adapter.run_trial(spec, session, on_started)
                if not isinstance(capture, TrialCapture) or (
                    not notified and capture.outcome == "completed"
                ):
                    raise ValueError("invalid_capture")
                if capture.outcome not in {"completed", "failed", "cancelled", "timed_out"}:
                    raise ValueError("invalid_outcome")
                if capture.reason is not None:
                    TypeAdapter(Reason).validate_python(capture.reason)
                if (capture.outcome == "completed") != (capture.reason is None):
                    raise ValueError("invalid_failure_reason")
                if capture.reason in {"cancelled", "deadline_exceeded"} and capture.outcome not in {
                    "cancelled",
                    "timed_out",
                }:
                    raise ValueError("stop_reasons_require_stop_outcomes")
                observations.extend(self._observations(capture.observations, self._adapter.metrics))
                effective = capture.effective_settings
                runtime, trial_flags = capture.runtime, capture.quality_flags
                runtime_counters = capture.runtime_counters
                outcome, reason = capture.outcome, capture.reason
                session.checkpoint()
            except Stopped as exc:
                reason = exc.reason
                outcome = "cancelled" if reason == "cancelled" else "timed_out"
            except Exception:
                outcome, reason = "failed", "runtime_failed"
            finally:
                # Cleanup has its own uncancelled budget. A prior cancellation must
                # never suppress release of an owned process or provider handle.
                cleanup = Control(
                    Event(),
                    self._clock()
                    + int(
                        (
                            spec.limits.shutdown_seconds
                            + (spec.limits.reap_seconds if self._local_cpu_profile else 0)
                        )
                        * 1e9
                    ),
                    self._clock,
                )
                for provider_index, provider in enumerate(started):
                    try:
                        items = provider.stop(cleanup)
                        if provider_index in failed_providers:
                            raise ValueError("provider_start_failed")
                        observations.extend(self._observations(items, provider.metrics))
                    except Exception:
                        flags.add("provider_failed")
                        observations.extend(
                            unavailable(m, "provider_failed") for m in provider.metrics
                        )
                    finally:
                        try:
                            provider.close(cleanup)
                            cleanup.checkpoint()
                        except Exception:
                            flags.add("cleanup_failed")
                try:
                    self._adapter.cleanup(cleanup)
                    cleanup.checkpoint()
                except Exception:
                    flags.add("cleanup_failed")
            if outcome == "completed":
                try:
                    session.checkpoint()
                except Stopped as exc:
                    reason = exc.reason
                    outcome = "cancelled" if reason == "cancelled" else "timed_out"
            # No duplicate/missing metric channels, no fallback to an estimate.
            present = {m.metric for m in observations}
            observations.extend(unavailable(m) for m in MetricId if m not in present)
            if outcome == "completed" and not any(m.status == "valid" for m in observations):
                outcome, reason = "failed", "no_observations"
            if "cleanup_failed" in flags and outcome == "completed":
                outcome, reason = "failed", "runtime_failed"
            if outcome != "completed":
                observations = [self._partial(m, reason or "runtime_failed") for m in observations]
            try:
                trial = TrialReport(
                    index=index,
                    outcome=outcome,
                    reason=reason,
                    observations=tuple(observations),
                    effective_settings=effective,
                    runtime=runtime,
                    runtime_counters=runtime_counters,
                    quality_flags=trial_flags,
                )
            except ValueError:
                trial = TrialReport(index=index, outcome="failed", reason="invalid_observation")
            trials.append(trial)
            if trial.outcome != "completed":
                break
        observed = any(
            m.source == "observed" and m.value is not None for t in trials for m in t.observations
        )
        last = trials[-1]
        profile = (
            {}
            if not self._local_cpu_profile
            else {
                "protocol_id": "llama_cpp_local_cpu_v1",
                "model_identity": "withheld_local",
                "comparison_eligibility": "ineligible_local_only",
                "upload_status": "disabled_m2",
            }
        )
        return LocalReport(
            run_id=uuid4(),
            outcome=last.outcome,
            reason=last.reason,
            requested_settings=spec.settings,
            trials=tuple(trials),
            quality_flags=tuple(sorted(flags)),
            test_only=self._test_only,
            evidence="measured" if observed and not self._test_only else "none",
            **profile,
        )

    def _observations(self, items, declared) -> tuple[MetricObservation, ...]:
        if not isinstance(items, tuple) or len(items) > len(MetricId):
            raise ValueError("invalid_observation")
        result = []
        for item in items:
            if not isinstance(item, MetricObservation):
                raise ValueError("untyped_observation")
            item = MetricObservation.model_validate(item)
            if item.source == "test_double":
                self._test_only = True
            if item.metric not in declared or item.metric in {m.metric for m in result}:
                raise ValueError("undeclared_observation")
            if self._test_only and item.value is not None:
                item = MetricObservation.model_validate(
                    item.model_copy(update={"source": "test_double"})
                )
            result.append(item)
        return tuple(result)

    @staticmethod
    def _partial(item: MetricObservation, reason) -> MetricObservation:
        if item.status != "valid":
            return item
        return MetricObservation.model_validate(
            item.model_copy(
                update={
                    "status": "incomplete",
                    "reason": reason,
                    "quality_flags": tuple(sorted(set(item.quality_flags) | {"incomplete_window"})),
                }
            )
        )
