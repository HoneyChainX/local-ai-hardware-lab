"""Explicitly approved private summary handoff. No agent uploader or publication."""

import os
import shutil
from pathlib import Path

from lahl_benchmark_schema import LocalReport
from lahl_benchmark_schema.qualification import (
    UNCERTAINTY_FLAGS,
    QualificationEnvironment,
    QualificationSummary,
    parse_summary,
    summary_bytes,
)

from .policy import plan, plan_digest, require, validate_grant, verify_execution

SUMMARY_NAME = "sanitized-summary.json"


def destination(environ):
    return Path(environ["RUNNER_TEMP"]) / "m2-private-evidence"


def private_write(path, body):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())


def project_report(report, environment, source_sha):
    from .worker import real_report_checks

    real_report_checks(report)
    checked = LocalReport.model_validate(report)
    require(checked.schema_version == "0.2.0-m2" and checked.agent_version == "0.2.0a2")
    summary = QualificationSummary(
        evidence_kind="measured_observation",
        source_commit=source_sha,
        plan_sha256=plan_digest(),
        requested_settings=checked.requested_settings,
        environment=QualificationEnvironment.model_validate(environment),
        trials=checked.trials,
        uncertainty_flags=UNCERTAINTY_FLAGS,
    )
    require(summary.model_revision == plan()["model"]["revision"])
    require(summary.model_sha256 == plan()["model"]["sha256"])
    require(summary.model_license == plan()["model"]["license"])
    return summary


def retain_worker_summary(root, grant, receipt, report, environment):
    if grant["retention_mode"] == "discard":
        return
    validate_grant(grant, receipt["source_sha"], grant["authorization_run_id"])
    require(receipt["plan_sha256"] == plan_digest())
    summary = project_report(report, environment, receipt["source_sha"])
    private_write(root / "data/work" / SUMMARY_NAME, summary_bytes(summary))


def stage_summary(environ, event, api, grant, body):
    # Recheck expiry, permissions, current main, one-use provenance, and LIVE private
    # visibility after measurement, immediately before consenting to artifact transfer.
    fresh = verify_execution(environ, event, api)
    require(fresh == grant and grant["retention_mode"] == "private_summary_v1")
    summary = parse_summary(body)
    require(summary.evidence_kind == "measured_observation")
    require(summary.source_commit == grant["source_sha"])
    require(summary.plan_sha256 == grant["plan_sha256"] == plan_digest())
    folder = destination(environ)
    folder.mkdir(mode=0o700)  # Existing directories/symlinks are refused.
    try:
        private_write(folder / SUMMARY_NAME, summary_bytes(summary))
        # Constant output only; no path, observation or native error enters job logs.
        with open(environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write("evidence_ready=true\n")
    except Exception:
        shutil.rmtree(folder)
        raise
