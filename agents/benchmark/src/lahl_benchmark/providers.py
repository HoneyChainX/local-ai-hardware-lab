"""Typed extension points. No runtime or sensor provider is shipped in M1.

Adapters/providers are trusted Python code, not plugins loaded from report input.
M2 must implement hard process deadlines and private owned-process attribution.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Event
from typing import Literal, Protocol

from lahl_benchmark_schema import MetricId, MetricObservation, RunSettings
from lahl_benchmark_schema.models import NativeCounters, Reason, RuntimeObservation

from .private import PrivateRunSpec


class Stopped(Exception):
    def __init__(self, reason: Literal["cancelled", "deadline_exceeded"]):
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True, slots=True)
class Control:
    """Cooperative deadlines; check before/after blocking work and in poll loops."""

    cancelled: Event
    deadline_ns: int
    clock: Callable[[], int] = time.perf_counter_ns

    def checkpoint(self) -> None:
        if self.cancelled.is_set():
            raise Stopped("cancelled")
        if self.clock() >= self.deadline_ns:
            raise Stopped("deadline_exceeded")

    def bounded(self, seconds: float) -> "Control":
        self.checkpoint()
        return Control(
            self.cancelled, min(self.deadline_ns, self.clock() + int(seconds * 1e9)), self.clock
        )


@dataclass(frozen=True, slots=True)
class TrialCapture:
    observations: tuple[MetricObservation, ...]
    effective_settings: RunSettings | None = None
    outcome: Literal["completed", "failed", "cancelled", "timed_out"] = "completed"
    reason: Reason | None = None
    runtime: RuntimeObservation | None = None
    quality_flags: tuple[Literal["partial_effective_settings", "cold_cache_unknown"], ...] = ()
    runtime_counters: NativeCounters | None = None


@dataclass(frozen=True, slots=True, repr=False)
class OwnedRuntime:
    """Private process/device attribution, supplied only AFTER an owned launch.

    M2 must derive creation_identity from the OS and check it before signalling
    or sampling a process. A PID alone cannot prevent process-reuse races.
    """

    pid: int
    creation_identity: int
    device_locator: str | None = None
    launched_ns: int | None = None

    def __post_init__(self):
        if type(self.pid) is not int or self.pid <= 0:
            raise ValueError("invalid_owned_process")
        if type(self.creation_identity) is not int or self.creation_identity < 0:
            raise ValueError("invalid_owned_process")

    def __repr__(self):
        return "OwnedRuntime(<private>)"


class RuntimeAdapter(Protocol):
    available: bool
    test_only: bool
    metrics: tuple[MetricId, ...]

    def run_trial(
        self, spec: PrivateRunSpec, control: Control, on_started: Callable[[OwnedRuntime], None]
    ) -> TrialCapture:
        """Fresh process; notify once after launch, apply startup/request budgets."""
        ...

    def cleanup(self, control: Control) -> None:
        """Idempotently release only owned resources; cancellation must not skip it."""
        ...


class SensorProvider(Protocol):
    test_only: bool
    metrics: tuple[MetricId, ...]

    def start(self, owned: OwnedRuntime, spec: PrivateRunSpec, control: Control) -> None: ...

    def stop(self, control: Control) -> tuple[MetricObservation, ...]: ...

    def close(self, control: Control) -> None: ...


class UnavailableAdapter:
    available = False
    test_only = False
    metrics: tuple[MetricId, ...] = ()

    def run_trial(
        self, spec: PrivateRunSpec, control: Control, on_started: Callable[[OwnedRuntime], None]
    ) -> TrialCapture:
        raise RuntimeError("adapter_not_implemented")

    def cleanup(self, control: Control) -> None:
        pass
