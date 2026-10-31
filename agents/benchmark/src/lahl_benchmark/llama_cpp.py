"""Real pinned llama.cpp CPU adapter. No model/runtime download or upload path.

Native protocol semantics are pinned to 8642541b255bfb5dc39cd351a178be09013a55d6.
No public catalog is supplied: this is a distinct local-only qualification profile.
"""

import math
import re
import secrets
import time

from lahl_benchmark_schema import MetricId, MetricObservation, RunSettings, unavailable
from lahl_benchmark_schema.models import (
    MAX_SAFE_INTEGER,
    ClockMetadata,
    NativeCounters,
    RuntimeObservation,
)

from .linux import has_children
from .process import Guardian, RuntimeFailure
from .providers import Stopped, TrialCapture
from .transport import SSE, Response

PIN = "8642541b255bfb5dc39cd351a178be09013a55d6"
# Newly authored project fixture, Apache-2.0. Not copied from a dataset or prompt.
# Tokenize locally WITH model-defined special tokens, take the first 512 IDs,
# then send only IDs (llama.cpp does not insert a second BOS for a token array).
FIXTURE = (
    "A quiet garden has a stone path beside a small pond. "
    "Morning light reaches the trees and the open wooden gate. "
    "A reader places a book on a table and watches the clouds. "
) * 256


def _count(value):
    return type(value) is int and 0 <= value <= MAX_SAFE_INTEGER


def _number(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= MAX_SAFE_INTEGER


def snapshot_counters(final):
    raw = final.get("timings", {})
    if not isinstance(raw, dict):
        return None
    result = {
        key: raw[key] for key in ("prompt_n", "cache_n", "predicted_n") if _count(raw.get(key))
    }
    result.update({key: raw[key] for key in ("prompt_ms", "predicted_ms") if _number(raw.get(key))})
    if "predicted_n" in result:
        result["decode_steps"] = max(result["predicted_n"] - 1, 0)
    return NativeCounters(**result)


def runtime_from_props(props, requested):
    match = re.fullmatch(r"b[0-9]{1,9}-([0-9a-f]{7,40})", props.get("build_info", ""))
    if match is None or not PIN.startswith(match[1]):
        raise RuntimeFailure("unsupported_runtime")
    context = props.get("default_generation_settings", {}).get("n_ctx")
    slots = props.get("total_slots")
    if not _count(context) or context < 1 or not _count(slots) or slots < 1:
        raise RuntimeFailure("protocol_mismatch")
    result = RuntimeObservation(
        reference_commit=PIN,
        reported_commit_prefix_length=len(match[1]),
        effective_context_tokens=context,
        effective_slots=slots,
    )
    if context != requested.context_tokens or slots != 1:
        raise RuntimeFailure("protocol_mismatch", runtime=result)
    return result


def effective_request(runtime, final, requested):
    params = final.get("generation_settings", {})
    # Compare reported effective request values. Do NOT copy unobserved batch,
    # microbatch, GPU-layer, or KV placement values from the request into 'effective'.
    expected = {
        "n_predict": requested.output_tokens,
        "seed": 0,
        "temperature": 0,
        "ignore_eos": True,
        "speculative.types": "none",
        "samplers": ["temperature"],
        "stop": [],
    }
    if not isinstance(params, dict):
        raise RuntimeFailure("protocol_mismatch")
    updates = {}
    for key, field in (("n_predict", "effective_output_limit"), ("seed", "effective_seed")):
        value = params.get(key)
        if _count(value) and (key != "n_predict" or value > 0):
            updates[field] = value
    if _number(params.get("temperature")):
        updates["effective_temperature"] = params["temperature"]
    if type(params.get("ignore_eos")) is bool:
        updates["effective_ignore_eos"] = params["ignore_eos"]
    if params.get("speculative.types") == "none":
        updates["effective_speculation"] = "disabled"
    snapshot = RuntimeObservation.model_validate(runtime.model_copy(update=updates))
    if any(params.get(key) != value for key, value in expected.items()):
        raise RuntimeFailure("protocol_mismatch", runtime=snapshot)
    if (
        type(params["n_predict"]) is not int
        or type(params["seed"]) is not int
        or type(params["ignore_eos"]) is not bool
    ):
        raise RuntimeFailure("protocol_mismatch", runtime=snapshot)
    if not _number(params["temperature"]):
        raise RuntimeFailure("protocol_mismatch", runtime=snapshot)
    return snapshot


def rates(final, requested):
    raw = final.get("timings")
    if not isinstance(raw, dict):
        raise RuntimeFailure("protocol_mismatch")
    if (
        not _count(raw.get("prompt_n"))
        or raw["prompt_n"] != requested.input_tokens
        or not _count(raw.get("predicted_n"))
        or raw["predicted_n"] != requested.output_tokens
        or type(raw.get("cache_n")) is not int
        or raw["cache_n"] != 0
        or type(final.get("tokens_evaluated")) is not int
        or final["tokens_evaluated"] != requested.input_tokens
        or type(final.get("tokens_predicted")) is not int
        or final["tokens_predicted"] != requested.output_tokens
        or final.get("truncated") is not False
        or final.get("stop_type") != "limit"
        or raw.get("draft_n", 0) != 0
        or raw.get("draft_n_accepted", 0) != 0
    ):
        raise RuntimeFailure("protocol_mismatch")
    observations = []
    for metric, count, duration_key, rate_key, scope, phase in (
        (
            MetricId.PROMPT_RATE,
            raw["prompt_n"],
            "prompt_ms",
            "prompt_per_second",
            "runtime_prompt_phase",
            "prompt",
        ),
        (
            MetricId.GENERATION_RATE,
            raw["predicted_n"] - 1,
            "predicted_ms",
            "predicted_per_second",
            "runtime_decode_steps",
            "generation",
        ),
    ):
        duration = raw.get(duration_key)
        reason = None
        if duration is None:
            reason = "counter_unavailable"
        elif not _number(duration) or duration <= 0:
            reason = "invalid_observation"
        elif duration < 0.001 or (
            metric == MetricId.GENERATION_RATE and (duration <= 0.001 or count < 1)
        ):
            reason = "clock_resolution"
        if reason is not None:
            observations.append(unavailable(metric, reason))
            continue
        value = 1000 * count / duration
        reported = raw.get(rate_key)
        if (
            not _number(reported)
            or not math.isclose(value, reported, rel_tol=1e-6, abs_tol=0.001)
            or not 0 < value <= MAX_SAFE_INTEGER
        ):
            observations.append(unavailable(metric, "invalid_observation"))
            continue
        counters = {
            "prompt_n": raw["prompt_n"],
            "cache_n": 0,
            "predicted_n": raw["predicted_n"],
            duration_key: duration,
        }
        observations.append(
            MetricObservation(
                metric=metric,
                status="valid",
                value=value,
                unit="tokens_per_second",
                scope=scope,
                method="llama_cpp_native_v080",
                source="observed",
                phase=phase,
                clock=ClockMetadata(resolution_ms=0.001),
                counters=NativeCounters(**counters),
            )
        )
    return tuple(observations)


class LlamaCppAdapter:
    available = True
    test_only = False
    local_cpu_profile = True
    metrics = tuple(metric for metric in MetricId if metric != MetricId.RAM_RSS)

    def __init__(self):
        self._guardian = None

    def run_trial(self, spec, control, on_started):
        observations, runtime, counters = [], None, None
        outcome, reason = "completed", None
        active = control
        try:
            # M2 profile is deliberately fixed; a different workload needs a separately
            # versioned profile rather than silently claiming the reference protocol.
            if spec.settings.backend != "cpu":
                raise RuntimeFailure("unsupported_backend")
            if spec.settings != RunSettings(trials=spec.settings.trials):
                raise RuntimeFailure("unsupported_profile")
            key = secrets.token_urlsafe(32)
            began = time.perf_counter_ns()
            active = control.bounded(spec.limits.startup_seconds)
            self._guardian = guardian = Guardian(spec, control, key)
            on_started(guardian.owned)
            startup = control.bounded(spec.limits.startup_seconds)
            # Preserve initial hard deadline, including guardian launch time.
            startup = type(startup)(
                startup.cancelled,
                min(startup.deadline_ns, began + int(spec.limits.startup_seconds * 1e9)),
                startup.clock,
            )
            active = startup
            while True:
                guardian.checkpoint(startup)
                response = None
                try:
                    response = Response(guardian, startup, key, "GET", "/health")
                    if response.status == 200 and response.json().get("status") == "ok":
                        break
                    if response.status != 503:
                        raise RuntimeFailure("protocol_mismatch")
                except (ConnectionRefusedError, ConnectionResetError, TimeoutError):
                    pass
                finally:
                    if response is not None:
                        response.close()
                control.cancelled.wait(0.05)
            ready = time.perf_counter_ns()
            observations.append(
                MetricObservation(
                    metric=MetricId.STARTUP,
                    status="valid",
                    value=(ready - guardian.owned.launched_ns) / 1e6,
                    unit="ms",
                    scope="process_startup_and_model_init",
                    method="monotonic_readiness",
                    source="observed",
                    phase="startup",
                    clock=ClockMetadata(
                        resolution_ms=time.get_clock_info("perf_counter").resolution * 1000,
                        readiness_poll_interval_ms=50,
                    ),
                )
            )
            request = control.bounded(spec.limits.request_seconds)
            active = request
            guardian.phase(request)
            props = self._json(guardian, request, key, "GET", "/props")
            runtime = runtime_from_props(props, spec.settings)
            del props
            tokenized = self._json(
                guardian,
                request,
                key,
                "POST",
                "/tokenize",
                {"content": FIXTURE, "add_special": True, "parse_special": False},
            )
            ids = tokenized.get("tokens")
            if (
                not isinstance(ids, list)
                or len(ids) < spec.settings.input_tokens
                or len(ids) > 100_000
                or any(type(item) is not int or not 0 <= item < 2**31 for item in ids)
            ):
                raise RuntimeFailure("protocol_mismatch")
            prompt = ids[: spec.settings.input_tokens]
            del ids, tokenized
            body = {
                "prompt": prompt,
                "n_predict": spec.settings.output_tokens,
                "stream": True,
                "return_tokens": True,
                "cache_prompt": False,
                "temperature": 0,
                "seed": 0,
                "samplers": ["temperature"],
                "ignore_eos": True,
                "stop": [],
                "return_progress": True,
            }
            stream = Response(guardian, request, key, "POST", "/completion", body)
            del prompt, body
            try:
                if stream.status != 200 or not stream.headers.get("content-type", "").startswith(
                    "text/event-stream"
                ):
                    raise RuntimeFailure("protocol_mismatch")
                parser, final = SSE(), None
                first_ns, received = None, 0
                for chunk in stream.chunks():
                    arrived_ns = time.perf_counter_ns()
                    for event in parser.feed(chunk):
                        if final is not None or "error" in event:
                            raise RuntimeFailure("protocol_mismatch")
                        if event.get("stop") is True:
                            final = event
                            continue
                        tokens = event.get("tokens", [])
                        if "prompt_progress" in event or event.get("stop") is not False:
                            continue
                        if not isinstance(tokens, list) or any(
                            type(token) is not int or not 0 <= token < 2**31 for token in tokens
                        ):
                            raise RuntimeFailure("protocol_mismatch")
                        if tokens:
                            if first_ns is None:
                                first_ns = arrived_ns
                            received += len(tokens)
                            if received > spec.settings.output_tokens:
                                raise RuntimeFailure("protocol_mismatch")
                        # Text and token arrays are never retained in a report.
                        del event
                parser.finish()
                if final is None or (received and received != spec.settings.output_tokens):
                    raise RuntimeFailure("protocol_mismatch")
                counters = snapshot_counters(final)
                runtime = effective_request(runtime, final, spec.settings)
                observations.extend(rates(final, spec.settings))
                if first_ns is None:
                    observations.append(unavailable(MetricId.TTFT, "counter_unavailable"))
                else:
                    observations.append(
                        MetricObservation(
                            metric=MetricId.TTFT,
                            status="valid",
                            value=(first_ns - stream.sent_ns) / 1e6,
                            unit="ms",
                            scope="client_loopback",
                            method="monotonic_token_event",
                            source="observed",
                            phase="prompt",
                            clock=ClockMetadata(
                                resolution_ms=time.get_clock_info("perf_counter").resolution * 1000
                            ),
                        )
                    )
                del final
            finally:
                stream.close()
            if has_children(guardian.owned.pid):
                raise RuntimeFailure("protocol_mismatch")
            control.checkpoint()
        except Stopped as exc:
            outcome = "cancelled" if exc.reason == "cancelled" else "timed_out"
            reason = exc.reason
        except (RuntimeFailure, OSError, ValueError, KeyError, TypeError) as exc:
            outcome = "failed"
            reason = exc.reason if isinstance(exc, RuntimeFailure) else "protocol_mismatch"
            if isinstance(exc, RuntimeFailure) and exc.runtime is not None:
                runtime = exc.runtime
            # A guardian kill can race an EOF, reset, or disappearing /proc entry.
            # Retain the causal deadline/cancellation instead of a parser error.
            try:
                active.checkpoint()
                if self._guardian is not None:
                    self._guardian.checkpoint(active)
            except Stopped as stopped:
                reason = stopped.reason
                outcome = "cancelled" if reason == "cancelled" else "timed_out"
            except (RuntimeFailure, OSError):
                if reason == "protocol_mismatch":
                    reason = "runtime_exited"
        # Stock v0.8.0 exposes no structured native model-load duration at the
        # allowed endpoints. Startup-to-ready is kept separate, never relabeled.
        observations.append(unavailable(MetricId.MODEL_LOAD, "counter_unavailable"))
        for metric in (MetricId.GPU_PROCESS, MetricId.GPU_DEVICE, MetricId.GPU_RESOURCE):
            if spec.settings.backend != "cpu":
                observations.append(unavailable(metric, "unsupported_backend"))
                continue
            observations.append(
                unavailable(metric, "not_applicable").model_copy(
                    update={"status": "not_applicable"}
                )
            )
        return TrialCapture(
            tuple(observations),
            outcome=outcome,
            reason=reason,
            runtime=runtime,
            runtime_counters=counters,
            quality_flags=("partial_effective_settings", "cold_cache_unknown"),
        )

    @staticmethod
    def _json(guardian, control, key, method, path, body=None):
        response = Response(guardian, control, key, method, path, body)
        try:
            if response.status != 200:
                raise RuntimeFailure("protocol_mismatch")
            return response.json()
        finally:
            response.close()

    def cleanup(self, control):
        if self._guardian is not None:
            self._guardian.close()
            self._guardian = None
