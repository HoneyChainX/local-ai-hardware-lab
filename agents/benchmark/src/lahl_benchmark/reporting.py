"""Closed report projection, bounded import, exact-byte preview, and private local export."""

import hashlib
import json
import os
import re
import secrets
import stat
from pathlib import Path

from lahl_benchmark_schema import LocalReport

MAX_REPORT_BYTES = 65_536
MAX_JSON_DEPTH = 32
_PRIVATE_TEXT = re.compile(
    r"[/\\]|(?:https?|file):|\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b|\b[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.\d\b",
    re.IGNORECASE,
)


class ReportError(ValueError):
    """Public error codes only. Never expose raw JSON, file paths, or validator input."""


def _scan(value, *, depth=0, key=None):
    if depth > MAX_JSON_DEPTH:
        raise ReportError("report_too_deep")
    if isinstance(value, dict):
        for name, item in value.items():
            if _PRIVATE_TEXT.search(name):
                raise ReportError("privacy_rejected")
            _scan(item, depth=depth + 1, key=name)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _scan(item, depth=depth + 1)
    elif isinstance(value, str) and key != "run_id" and _PRIVATE_TEXT.search(value):
        raise ReportError("privacy_rejected")


def sanitized_bytes(report: LocalReport) -> bytes:
    """Revalidate at the serialization boundary, including nested constructed models."""
    try:
        checked = LocalReport.model_validate(report)
        if checked.test_only:
            raise ReportError("test_report_not_exportable")
        data = checked.model_dump(mode="json")
        if checked.schema_version == "0.2.0-m1":
            # Preserve the frozen M1 wire contract on explicit legacy re-export.
            # Do not label new runtime fields or methods as the old closed schema.
            if (
                checked.agent_version != "0.2.0a1"
                or checked.protocol_id != "llama_cpp_text_fresh_v1"
                or checked.model_identity != "withheld_m1"
                or checked.comparison_eligibility != "ineligible_m1"
                or checked.upload_status != "disabled_m1"
            ):
                raise ReportError("invalid_legacy_report")
            new_reasons = {
                "unsupported_platform",
                "unsupported_runtime",
                "unsupported_backend",
                "unsupported_profile",
                "plan_changed",
                "unsafe_environment",
                "protocol_mismatch",
                "runtime_exited",
                "port_conflict",
            }
            if checked.reason in new_reasons:
                raise ReportError("invalid_legacy_report")
            for trial in data["trials"]:
                if (
                    trial["runtime"] is not None
                    or trial["runtime_counters"] is not None
                    or trial["quality_flags"]
                    or trial["reason"] in new_reasons
                ):
                    raise ReportError("invalid_legacy_report")
                for name in ("runtime", "runtime_counters", "quality_flags"):
                    trial.pop(name)
                for observation in trial["observations"]:
                    if (
                        observation["method"] == "linux_proc_stat_rss"
                        or observation["reason"] in new_reasons
                        or set(observation["quality_flags"]) & {"coverage_gap", "incomplete_scope"}
                    ):
                        raise ReportError("invalid_legacy_report")
                    counters = observation["counters"]
                    if counters is not None:
                        if (
                            counters.pop("decode_steps") is not None
                            or counters["cache_n"] is None
                            or any(
                                counters[key] is None or counters[key] <= 0
                                for key in ("prompt_n", "predicted_n", "prompt_ms", "predicted_ms")
                            )
                        ):
                            raise ReportError("invalid_legacy_report")
        _scan(data)
        body = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        if len(body) > MAX_REPORT_BYTES:
            raise ReportError("report_too_large")
        return body
    except ReportError:
        raise
    except (ValueError, TypeError, RecursionError):
        raise ReportError("invalid_report") from None


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ReportError("duplicate_json_key")
        result[key] = value
    return result


def parse_report(body: bytes) -> LocalReport:
    if not isinstance(body, bytes) or len(body) > MAX_REPORT_BYTES:
        raise ReportError("report_too_large")
    try:
        data = json.loads(
            body,
            object_pairs_hook=_pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(ReportError("nonfinite_json")),
        )
        _scan(data)
        report = LocalReport.model_validate(data)
        sanitized_bytes(report)
        return report
    except ReportError:
        raise
    except (ValueError, TypeError, RecursionError):
        raise ReportError("invalid_report") from None


def read_report(path: str | Path) -> LocalReport:
    """Do not follow symlinks or open pipes/devices; bound reads before parsing."""
    if os.name != "posix":
        raise ReportError("secure_file_io_unsupported")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ReportError("report_must_be_regular_file")
            body = handle.read(MAX_REPORT_BYTES + 1)
    except OSError:
        raise ReportError("report_read_failed") from None
    return parse_report(body)


def preview(report: LocalReport) -> str:
    body = sanitized_bytes(report)
    details = ""
    if report.protocol_id == "llama_cpp_local_cpu_v1":
        from .summary import summaries

        details = (
            "Within-run descriptive summaries; partial/failed trials excluded; no accuracy claim.\n"
        )
        for row in summaries(report):
            details += (
                f"{row.metric} [{row.method}, {row.scope}, {row.phase}]: "
                f"valid={row.valid_count}, attempted={row.attempted_trials}, "
                f"requested={row.requested_trials}; "
                f"min/median/max={row.minimum}/{row.median}/{row.maximum} {row.unit}\n"
            )
    return (
        "Local report; unverified, redacted_partial. "
        "Schema validation is not acquisition attestation.\n"
        "Upload: disabled; destination: none; visibility: local only.\n"
        + details
        + f"Canonical UTF-8 JSON: {len(body)} bytes; SHA-256: {hashlib.sha256(body).hexdigest()}\n"
        + body.decode()
    )


def export_report(report: LocalReport, destination: str | Path) -> None:
    """Atomically create a new 0600 file. Existing files/symlinks are never overwritten.

    Resolve the directory once and use dir_fd throughout. Link a fully fsynced
    private temporary file into place, then unlink the temporary name. This gives
    atomic visibility without a check-then-replace race or changing the process umask.
    A filesystem without the required POSIX operations fails closed.
    """
    body = sanitized_bytes(report)
    if os.name != "posix":
        raise ReportError("secure_file_io_unsupported")
    target = Path(destination)
    if target.name in {"", ".", ".."}:
        raise ReportError("invalid_destination")
    directory = None
    temporary = None
    try:
        directory = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        temporary = ".lahl-" + secrets.token_hex(16) + ".tmp"
        fd = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=directory,
        )
        with os.fdopen(fd, "wb") as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(
            temporary,
            target.name,
            src_dir_fd=directory,
            dst_dir_fd=directory,
            follow_symlinks=False,
        )
        os.unlink(temporary, dir_fd=directory)
        temporary = None
        os.fsync(directory)
    except OSError:
        raise ReportError("report_export_failed") from None
    finally:
        if directory is not None:
            try:
                if temporary is not None:
                    os.unlink(temporary, dir_fd=directory)
            finally:
                os.close(directory)
