"""Local privacy and CLI tests; no real runtime, hardware, or benchmark data."""

import hashlib
import io
import json
import os
import stat
from uuid import uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st
from lahl_benchmark import cli
from lahl_benchmark.controller import RunController
from lahl_benchmark.private import PrivateRunSpec
from lahl_benchmark.reporting import (
    MAX_REPORT_BYTES,
    ReportError,
    export_report,
    parse_report,
    preview,
    read_report,
    sanitized_bytes,
)
from lahl_benchmark_schema import LocalReport, RunSettings

CANARIES = (
    "canary prompt words",
    "completion-secret",
    "[452, 1359]",
    "/home/private/model.gguf",
    "private-model.gguf",
    "SN-SECRET-1",
    "GPU-c5e9a432-97c2-457b-a332-9ca989345ef7",
    "0000:01:00.0",
    "ab:cd:ef:12:34:56",
    "private-host",
    "private-user",
    "pid-90123",
    "Bearer opaque-secret",
    "runtime-session-secret",
    "RAW-LOG-SECRET",
)


def no_run():
    return LocalReport(
        run_id=uuid4(),
        outcome="not_run",
        reason="adapter_not_implemented",
        requested_settings=RunSettings(),
    )


class Terminal(io.StringIO):
    def isatty(self):
        return True


def test_canonical_preview_digest_is_exact_exported_bytes(tmp_path):
    report = no_run()
    body = sanitized_bytes(report)
    text = preview(report)
    assert text.splitlines()[-1].encode() == body
    assert hashlib.sha256(body).hexdigest() in text
    assert f"{len(body)} bytes" in text
    assert "unverified" in text and "destination: none" in text
    destination = tmp_path / "report.json"
    export_report(report, destination)
    assert destination.read_bytes() == body
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600
    assert read_report(destination) == report
    assert list(tmp_path.iterdir()) == [destination]


def test_export_never_clobbers_existing_or_symlink(tmp_path):
    target = tmp_path / "existing.json"
    target.write_text("private original")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    for destination in (target, link):
        with pytest.raises(ReportError, match="report_export_failed"):
            export_report(no_run(), destination)
    assert target.read_text() == "private original"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["existing.json", "link.json"]
    with pytest.raises(ReportError, match="report_read_failed"):
        read_report(link)


def test_export_rejects_symlink_directory(tmp_path):
    directory = tmp_path / "real"
    directory.mkdir()
    link = tmp_path / "linked"
    link.symlink_to(directory, target_is_directory=True)
    with pytest.raises(ReportError):
        export_report(no_run(), link / "report.json")
    assert list(directory.iterdir()) == []


def test_atomic_write_failure_cleans_temp_and_leaves_no_partial_report(tmp_path, monkeypatch):
    def fail(*args):
        raise OSError("PRIVATE_WRITE_EXCEPTION")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(ReportError, match="^report_export_failed$"):
        export_report(no_run(), tmp_path / "report.json")
    assert list(tmp_path.iterdir()) == []


def test_read_rejects_large_files_and_non_regular_files_without_blocking(tmp_path):
    large = tmp_path / "large.json"
    large.write_bytes(b" " * (MAX_REPORT_BYTES + 1))
    with pytest.raises(ReportError, match="report_too_large"):
        read_report(large)
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    with pytest.raises(ReportError, match="report_must_be_regular_file"):
        read_report(pipe)


@pytest.mark.parametrize(
    "body",
    [
        b"NaN",
        b"Infinity",
        b"-Infinity",
        b"{",
        b"\xff",
        b"null",
        b"[]",
        b'{"x":1,"x":2}',
        b"[" * 2000 + b"]" * 2000,
    ],
)
def test_malformed_json_rejected_generically(body):
    with pytest.raises(ReportError):
        parse_report(body)


def test_test_only_and_constructed_model_bypasses_rejected():
    report = no_run()
    for forged in (
        report.model_copy(update={"test_only": True}),
        report.model_copy(update={"outcome": "completed"}),
        report.model_copy(update={"requested_settings": {"private": "SECRET"}}),
    ):
        with pytest.raises(ReportError):
            sanitized_bytes(forged)


@pytest.mark.parametrize("canary", CANARIES)
def test_private_values_and_exception_text_never_enter_report(canary, monkeypatch):
    # Even deliberately hostile private inputs cannot change the closed projection.
    spec = PrivateRunSpec("/private/bin", "/private/model", device_locator=canary)
    controller = RunController()
    report = controller.run(spec, controller.approve(spec, confirmed=True))
    body = sanitized_bytes(report)
    assert canary.encode() not in body
    assert "private" not in preview(report)
    injected = report.model_dump(mode="json")
    injected["raw_log"] = canary
    with pytest.raises(ReportError):
        parse_report(json.dumps(injected).encode())


@given(st.text(max_size=100))
def test_arbitrary_private_string_cannot_become_report_metadata(secret):
    raw = no_run().model_dump(mode="json")
    raw["metadata"] = {"value": secret}
    with pytest.raises(ReportError):
        parse_report(json.dumps(raw).encode())


def test_confirmation_requires_live_terminal_exact_action():
    spec = PrivateRunSpec("bin", "model")
    for input_text in ("", "\n", "yes\n", "run\n", " RUN\n", "RUN \n", "RUN"):
        assert not cli.confirm_run(spec, stdin=Terminal(input_text), stdout=Terminal())
    assert not cli.confirm_run(spec, stdin=io.StringIO("RUN\n"), stdout=Terminal())
    assert not cli.confirm_run(spec, stdin=Terminal("RUN\n"), stdout=io.StringIO())
    output = Terminal()
    assert cli.confirm_run(spec, stdin=Terminal("RUN\n"), stdout=output)
    assert "PRIVATE LOCAL PLAN" in output.getvalue()
    assert "Run approval grants no upload permission" in output.getvalue()


def test_readonly_cli_does_not_probe_or_launch_anything(capsys, tmp_path):
    assert cli.main(["capabilities"]) == 0
    capability = json.loads(capsys.readouterr().out)
    assert capability["runtime_adapter_available"] is False
    assert capability["uploads_enabled"] is False
    assert cli.main(["plan", "--executable", "/does/not/exist", "--model", "/not/opened"]) == 0
    assert "unavailable" in capsys.readouterr().out
    path = tmp_path / "report.json"
    export_report(no_run(), path)
    assert cli.main(["preview", str(path)]) == 0
    assert "unverified" in capsys.readouterr().out
    other = tmp_path / "copy.json"
    assert cli.main(["export", str(path), "--output", str(other)]) == 0
    assert other.read_bytes() == path.read_bytes()
    assert cli.main(["upload"]) == 2
    assert capsys.readouterr().err == "upload_disabled_m1\n"


def test_cli_run_refuses_redirected_input_env_and_yes_flag(capsys, monkeypatch):
    monkeypatch.setattr(cli.sys, "stdin", io.StringIO("RUN\n"))
    monkeypatch.setenv("LAHL_BENCHMARK_CONSENT", "yes")
    args = ["run", "--executable", "/private/executable", "--model", "/private/model"]
    assert cli.main(args) == 2
    assert capsys.readouterr().err == "execution_not_approved\n"
    assert cli.main([*args, "--yes"]) == 2
    result = capsys.readouterr()
    assert result.out == "" and result.err == "invalid_arguments\n"


def test_approved_cli_run_only_exports_not_run_report(capsys, monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "confirm_run", lambda spec: True)
    target = tmp_path / "report.json"
    assert (
        cli.main(
            [
                "run",
                "--executable",
                "/private/bin",
                "--model",
                "/private/model",
                "--output",
                str(target),
            ]
        )
        == 3
    )
    result = capsys.readouterr()
    assert "/private" not in result.out + result.err
    report = read_report(target)
    assert report.outcome == "not_run" and report.evidence == "none" and not report.trials


@pytest.mark.parametrize(
    "args",
    [
        ["preview", "/private/secret-missing.json"],
        ["plan", "--executable", "secret\x1btext", "--model", "/private/model"],
        ["plan", "--executable", "binary", "--model", "https://private/model"],
        ["plan", "--executable", "binary", "--model", "model", "--trials", "SECRET"],
        ["private-command"],
    ],
)
def test_cli_errors_redact_private_arguments(args, capsys):
    assert cli.main(args) == 2
    result = capsys.readouterr()
    assert result.out == ""
    assert result.err in {"invalid_arguments\n", "invalid_local_input\n", "report_read_failed\n"}
