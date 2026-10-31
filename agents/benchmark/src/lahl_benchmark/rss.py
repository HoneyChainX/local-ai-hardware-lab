"""Linux root-process RSS sampled maximum, including startup; never unique RAM."""

import os
import time
from threading import Event, Thread

from lahl_benchmark_schema import MetricId, MetricObservation, Sampling, unavailable

from .linux import has_children, process_state


class LinuxRssProvider:
    metrics = (MetricId.RAM_RSS,)
    test_only = False

    def start(self, owned, spec, control):
        self._owned = owned
        self._stop = Event()
        self._samples = 0
        self._missing = 0
        self._maximum = None
        self._gap = 0
        self._children = False
        self._began = self._last = time.perf_counter_ns()
        self._sample()
        self._thread = Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _sample(self):
        now = time.perf_counter_ns()
        self._gap = max(self._gap, now - self._last)
        self._last = now
        try:
            state, identity, pages = process_state(self._owned.pid)
            if state == "Z" or identity != self._owned.creation_identity or pages < 0:
                raise ValueError("unavailable_process")
            value = pages * os.sysconf("SC_PAGE_SIZE")
            if value > 2**53 - 1:
                raise ValueError("invalid_memory")
            self._children |= has_children(self._owned.pid)
            self._maximum = value if self._maximum is None else max(self._maximum, value)
            self._samples += 1
        except (OSError, ValueError, IndexError):
            self._missing += 1

    def _loop(self):
        while not self._stop.wait(0.1):
            self._sample()

    def stop(self, control):
        self._stop.set()
        self._thread.join(timeout=0.3)
        if self._thread.is_alive():
            raise RuntimeError("provider_failed")
        self._sample()
        end = time.perf_counter_ns()
        self._gap = max(self._gap, end - self._last)
        if self._maximum is None:
            return (unavailable(MetricId.RAM_RSS, "counter_unavailable"),)
        flags = ["sampled_maximum"]
        if self._missing:
            flags.append("coverage_gap")
        if self._children:
            flags.extend(("incomplete_scope", "incomplete_window"))
        return (
            MetricObservation(
                metric=MetricId.RAM_RSS,
                status="incomplete" if self._children else "valid",
                reason="coverage_gap" if self._children else None,
                value=self._maximum,
                unit="bytes",
                scope="runtime_root_process",
                method="linux_proc_stat_rss",
                source="observed",
                phase="whole_trial",
                sampling=Sampling(
                    samples=self._samples,
                    missing_samples=self._missing,
                    requested_interval_ms=100,
                    maximum_gap_ms=self._gap / 1e6,
                    window_start_ms=(self._began - (self._owned.launched_ns or self._began)) / 1e6,
                    window_end_ms=(end - (self._owned.launched_ns or self._began)) / 1e6,
                ),
                quality_flags=tuple(flags),
            ),
        )

    def close(self, control):
        if hasattr(self, "_stop"):
            self._stop.set()
        if hasattr(self, "_thread"):
            self._thread.join(timeout=0.3)
