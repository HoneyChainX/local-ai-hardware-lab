"""TEST DOUBLES ONLY. Native timing numbers below are not acquired benchmarks."""

import json
from dataclasses import replace
from threading import Event
from uuid import uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st
from lahl_benchmark import cli, rss
from lahl_benchmark.controller import ConsentError, RunController
from lahl_benchmark.llama_cpp import (
    PIN,
    effective_request,
    rates,
    runtime_from_props,
    snapshot_counters,
)
from lahl_benchmark.private import FileIdentity, Limits, PrivateRunSpec, prepare_local_spec
from lahl_benchmark.process import RuntimeFailure, safe_parent_environment
from lahl_benchmark.providers import Control, OwnedRuntime
from lahl_benchmark.summary import summaries
from lahl_benchmark.transport import MAX_FRAME, SSE, Response, parse_json
from lahl_benchmark_schema import LocalReport, RunSettings, TrialReport


def final():
    return {
        "stop": True,
        "stop_type": "limit",
        "truncated": False,
        "tokens_evaluated": 512,
        "tokens_predicted": 128,
        "tokens_cached": 639,
        "generation_settings": {
            "n_predict": 128,
            "temperature": 0,
            "seed": 0,
            "ignore_eos": True,
            "speculative.types": "none",
            "samplers": ["temperature"],
            "stop": [],
        },
        "timings": {
            "cache_n": 0,
            "prompt_n": 512,
            "prompt_ms": 100,
            "prompt_per_second": 5120,
            "predicted_n": 128,
            "predicted_ms": 1000,
            "predicted_per_second": 127,
        },
    }


def props():
    return {
        "build_info": "b1-8642541",
        "default_generation_settings": {"n_ctx": 4096},
        "total_slots": 1,
    }


def test_source_pinned_generation_steps_and_cache_semantics():
    prompt, generation = rates(final(), RunSettings())
    assert prompt.value == 5120
    assert generation.value == 127  # predicted_n - 1, NOT predicted_n.
    assert generation.counters.predicted_n == 128
    assert prompt.counters.prompt_n == 512
    assert prompt.counters.cache_n == 0  # tokens_cached=639 is retained context, NOT reuse.
    snapshot = snapshot_counters(final())
    assert snapshot.predicted_n == 128 and snapshot.decode_steps == 127


@pytest.mark.parametrize(
    "key,value",
    [
        ("cache_n", 1),
        ("cache_n", None),
        ("prompt_n", 511),
        ("prompt_n", True),
        ("predicted_n", 127),
        ("draft_n", 1),
    ],
)
def test_invalid_actual_counters_fail_protocol(key, value):
    data = final()
    data["timings"][key] = value
    with pytest.raises(RuntimeFailure, match="protocol_mismatch"):
        rates(data, RunSettings())


@pytest.mark.parametrize("value", [None, 0, -1, float("nan"), float("inf"), True, "100", 0.001])
def test_invalid_generation_duration_does_not_invalidate_independent_prompt(value):
    data = final()
    data["timings"]["predicted_ms"] = value
    prompt, generation = rates(data, RunSettings())
    assert prompt.status == "valid"
    assert generation.value is None and generation.status == "unavailable"


@pytest.mark.parametrize("field", ["prompt_per_second", "predicted_per_second"])
def test_native_rate_consistency_check_is_not_an_accuracy_claim(field):
    data = final()
    data["timings"][field] += 1
    assert sum(metric.status == "valid" for metric in rates(data, RunSettings())) == 1


@pytest.mark.parametrize(
    "info",
    ["v0.8.0", "b1-deadbee", "b1-8642541-dirty", "b1-8642541\nSECRET", "https://secret/private"],
)
def test_unknown_or_dirty_builds_are_not_interpreted_with_pinned_parser(info):
    data = props() | {"build_info": info}
    with pytest.raises(RuntimeFailure, match="unsupported_runtime"):
        runtime_from_props(data, RunSettings())


def test_effective_settings_are_observed_and_unexposed_fields_stay_null():
    runtime = runtime_from_props(props(), RunSettings())
    assert runtime.reference_commit == PIN and runtime.reported_commit_prefix_length == 7
    result = effective_request(runtime, final(), RunSettings())
    assert result.effective_output_limit == 128 and result.effective_ignore_eos is True
    assert result.effective_batch_tokens is None and result.effective_gpu_layers is None
    assert result.settings_verification == "partial"
    bad = final()
    bad["generation_settings"]["n_predict"] = 64
    with pytest.raises(RuntimeFailure):
        effective_request(runtime, bad, RunSettings())


@pytest.mark.parametrize("line_end", [b"\n", b"\r\n"])
@given(split=st.integers(min_value=1, max_value=60))
def test_split_sse_frames_comments_multiple_events_and_empty_token_text(line_end, split):
    event = b'data: {"stop":false,"tokens":[1],"content":""}'
    wire = b": ping" + line_end * 2 + event + line_end * 2 + b'data: {"stop":true}' + line_end * 2
    parser, output = SSE(), []
    for start in range(0, len(wire), split):
        output.extend(parser.feed(wire[start : start + split]))
    parser.finish()
    assert output == [{"stop": False, "tokens": [1], "content": ""}, {"stop": True}]


@pytest.mark.parametrize(
    "wire",
    [b"data: {", b"data: " + b"x" * MAX_FRAME, b'data: {"x":NaN}\n\n', b'data: {"x":1,"x":2}\n\n'],
)
def test_sse_truncation_nonfinite_duplicates_and_frame_limits(wire):
    with pytest.raises(RuntimeFailure):
        parser = SSE()
        parser.feed(wire)
        parser.finish()


@pytest.mark.parametrize("raw", [b"[]", b"null", b'{"x":Infinity}', b'{"x":1,"x":2}', b"[" * 3000])
def test_runtime_json_is_bounded_and_errors_are_redacted(raw):
    with pytest.raises(RuntimeFailure, match="^protocol_mismatch$"):
        parse_json(raw)


@pytest.mark.parametrize(
    "name",
    [
        "LLAMA_ARG_MODEL",
        "GGML_CUDA_DISABLE_GRAPHS",
        "CUDA_VISIBLE_DEVICES",
        "LD_PRELOAD",
        "DYLD_LIBRARY_PATH",
        "LLAMA_API_KEY",
    ],
)
def test_ambient_runtime_device_or_loader_overrides_are_rejected(name, monkeypatch):
    monkeypatch.setenv(name, "SECRET")
    with pytest.raises(RuntimeFailure, match="unsafe_environment"):
        safe_parent_environment()


def test_plan_identity_adapter_and_limits_are_part_of_one_use_consent():
    spec = PrivateRunSpec("bin", "model")
    for change in (
        {"adapter": "llama_cpp_v080_cpu"},
        {"model_identity": FileIdentity(1, 2, 3, 4, 5)},
        {"limits": Limits(request_seconds=2)},
    ):
        controller = RunController()
        approval = controller.approve(spec, confirmed=True)
        with pytest.raises(ConsentError):
            controller.run(replace(spec, **change), approval)


def test_m2_planning_reads_only_metadata_and_never_launches(tmp_path, capsys):
    binary, model = tmp_path / "runtime", tmp_path / "model"
    binary.write_text("untrusted file is NEVER executed")
    model.write_text("no model content is read at plan time")
    args = ["--adapter", "llama-cpp", "--executable", str(binary), "--model", str(model)]
    assert cli.main(["plan", *args]) == 0
    assert "trusted code" in capsys.readouterr().out
    assert cli.main(["run", *args]) == 2
    assert capsys.readouterr().err == "execution_not_approved\n"
    assert cli.main(["capabilities", "--adapter", "llama-cpp"]) == 0
    assert json.loads(capsys.readouterr().out)["qualification"] == "pending"


def test_m2_stat_rejects_final_symlinks(tmp_path):
    binary = tmp_path / "real"
    binary.write_text("never executed")
    link = tmp_path / "link"
    link.symlink_to(binary)
    with pytest.raises(ValueError):
        prepare_local_spec(str(link), str(binary), RunSettings(), Limits())


def test_rss_missing_identity_is_unavailable_not_zero(monkeypatch):
    def exited(pid):
        raise FileNotFoundError("PRIVATE PID")

    monkeypatch.setattr(rss, "process_state", exited)
    provider = rss.LinuxRssProvider()
    control = Control(Event(), 2**63)
    provider.start(OwnedRuntime(123, 1), None, control)
    result = provider.stop(control)[0]
    provider.close(control)
    assert result.value is None and result.reason == "counter_unavailable"


def test_rss_units_sampling_can_miss_a_peak_and_child_scope_is_incomplete(monkeypatch):
    # The 99-page spike lies between samples: provider reports sampled maximum 2,
    # never claims the true peak. This is a deterministic sensor TEST DOUBLE.
    pages = iter([1, 2])
    monkeypatch.setattr(rss, "process_state", lambda pid: ("R", 1, next(pages)))
    monkeypatch.setattr(rss, "has_children", lambda pid: True)
    provider, control = rss.LinuxRssProvider(), Control(Event(), 2**63)
    provider.start(OwnedRuntime(123, 1), None, control)
    result = provider.stop(control)[0]
    provider.close(control)
    import os

    assert result.value == 2 * os.sysconf("SC_PAGE_SIZE")
    assert result.status == "incomplete" and "incomplete_scope" in result.quality_flags
    assert result.sampling.samples == 2 and "sampled_maximum" in result.quality_flags


def test_summaries_include_attempt_count_and_exclude_failed_trials():
    values = rates(final(), RunSettings())
    values = tuple(value.model_copy(update={"source": "test_double"}) for value in values)
    report = LocalReport(
        run_id=uuid4(),
        outcome="failed",
        reason="runtime_failed",
        test_only=True,
        requested_settings=RunSettings(),
        trials=(
            TrialReport(index=1, outcome="completed", observations=values),
            TrialReport(index=2, outcome="failed", reason="runtime_failed"),
        ),
    )
    summary = summaries(report)
    assert len(summary) == 2
    assert all(
        row.requested_trials == 3 and row.attempted_trials == 2 and row.valid_count == 1
        for row in summary
    )
    assert summary[0].minimum == summary[0].median == summary[0].maximum


@pytest.mark.parametrize(
    "headers,wire,expected",
    [
        ({"transfer-encoding": "chunked"}, b"3\r\nabc\r\n2\r\nde\r\n0\r\n\r\n", b"abcde"),
        ({"content-length": "5"}, b"abcde", b"abcde"),
    ],
)
def test_http_decoding_does_not_buffer_until_full_body(headers, wire, expected):
    # Model one-byte socket reads, exercising arbitrary wire splits without sockets.
    response = Response.__new__(Response)
    response.buffer, response.headers = b"", headers
    pieces = iter(bytes([byte]) for byte in wire)
    response._recv = lambda: next(pieces)
    chunks = iter(response.chunks())
    assert next(chunks) == b"a"  # Token events can be parsed before the whole body arrives.
    assert b"a" + b"".join(chunks) == expected


@pytest.mark.parametrize(
    "headers,wire",
    [
        ({"transfer-encoding": "chunked"}, b"100000000\r\n"),
        ({"transfer-encoding": "chunked"}, b"1;extension\r\nx\r\n"),
        ({"transfer-encoding": "chunked"}, b"1\r\nxXX"),
        ({"content-length": "-1"}, b""),
        ({"content-length": "999999999"}, b""),
        ({}, b""),
    ],
)
def test_invalid_http_framing_is_bounded(headers, wire):
    response = Response.__new__(Response)
    response.buffer, response.headers = wire, headers
    with pytest.raises(RuntimeFailure):
        list(response.chunks())


def test_unapproved_endpoint_is_refused_before_any_socket():
    with pytest.raises(RuntimeFailure, match="protocol_mismatch"):
        Response(None, None, "secret", "GET", "https://remote.invalid/private")


def test_overflowed_exponent_is_not_finite_runtime_json():
    with pytest.raises(RuntimeFailure, match="protocol_mismatch"):
        parse_json(b'{"timings":{"prompt_ms":1e999}}')


def test_foreign_listener_is_never_contacted(monkeypatch):
    from types import SimpleNamespace

    from lahl_benchmark import transport

    monkeypatch.setattr(transport, "owned_listener", lambda *args: False)
    guardian = SimpleNamespace(
        checkpoint=lambda control: None, port=1234, owned=OwnedRuntime(123, 1)
    )
    with pytest.raises(ConnectionRefusedError):
        Response(guardian, None, "SECRET", "GET", "/health")


def test_legacy_m1_report_keeps_its_frozen_wire_version():
    from lahl_benchmark.reporting import parse_report, sanitized_bytes

    report = LocalReport(
        run_id=uuid4(),
        outcome="not_run",
        reason="adapter_not_implemented",
        requested_settings=RunSettings(),
        schema_version="0.2.0-m1",
        agent_version="0.2.0a1",
    )
    body = sanitized_bytes(report)
    assert parse_report(body).schema_version == "0.2.0-m1"
    assert sanitized_bytes(parse_report(body)) == body


def test_unsupported_accelerator_returns_typed_failure_without_execution():
    from lahl_benchmark.llama_cpp import LlamaCppAdapter

    spec = PrivateRunSpec("never-executed", "never-opened", RunSettings(backend="cuda"))
    controller = RunController(LlamaCppAdapter())
    report = controller.run(spec, controller.approve(spec, confirmed=True))
    assert report.outcome == "failed" and report.reason == "unsupported_backend"
    assert report.evidence == "none"
    assert all(item.value is None for item in report.trials[0].observations)
