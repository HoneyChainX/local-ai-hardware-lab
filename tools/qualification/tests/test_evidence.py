"""Offline, explicitly simulated data only. Never a measured benchmark artifact.

Tests changing source labels exercise rejection/authorization logic, not the
provenance of the synthetic numbers. No observations are saved as release data.
"""

import json
import math
from types import SimpleNamespace

import pytest
from hypothesis import given
from hypothesis import strategies as st
from lahl_benchmark_schema.qualification import (
    MAX_EVIDENCE_BYTES,
    UNCERTAINTY_FLAGS,
    EvidenceError,
    QualificationEnvironment,
    QualificationSummary,
    parse_summary,
    summary_bytes,
)
from pydantic import ValidationError

from tools.qualification import evidence, github, policy, resources, worker

from .test_authorization import API, SHA, context, grant
from .test_scientific_gate import fixture_report


def fixture_environment():
    return QualificationEnvironment(
        kernel={"major": 6, "minor": 8, "patch": 0},
        python={"major": 3, "minor": 12, "patch": 3},
        affinity_logical_cpus=2,
        page_bytes=4096,
        monotonic_resolution_ms=0.001,
        cpu_quota_us=100000,
        cpu_period_us=100000,
    )


def fixture_summary():
    return QualificationSummary(
        evidence_kind="simulated_fixture",
        source_commit=SHA,
        plan_sha256=policy.plan_digest(),
        requested_settings=fixture_report().requested_settings,
        trials=fixture_report().trials,
        environment=fixture_environment(),
        uncertainty_flags=UNCERTAINTY_FLAGS,
    )


def producer_shape_fixture():
    """Use the actual M2 parser, then mark every synthetic output test_double.

    No process, binary, model, approval or real observation is involved. Unlike
    the original hand-built summary fixture, these counters have the producer's
    phase-specific omissions, while the trial keeps the full native snapshot.
    """
    from lahl_benchmark.llama_cpp import rates, snapshot_counters

    base = fixture_summary()
    final = {
        "stop_type": "limit",
        "truncated": False,
        "tokens_evaluated": 512,
        "tokens_predicted": 128,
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
    parsed = tuple(
        item.model_copy(update={"source": "test_double"})
        for item in rates(final, base.requested_settings)
    )
    trials = tuple(
        trial.model_copy(
            update={
                "observations": (*parsed, *trial.observations[2:]),
                "runtime_counters": snapshot_counters(final),
            }
        )
        for trial in base.trials
    )
    return base.model_copy(update={"trials": trials})


def test_m2_producer_phase_counters_can_enter_summary_without_fabricating_missing_fields():
    candidate = producer_shape_fixture()
    first = candidate.trials[0]
    assert first.observations[0].counters.predicted_ms is None
    assert first.observations[1].counters.prompt_ms is None
    assert first.observations[0].counters.decode_steps is None
    assert first.runtime_counters.decode_steps == 127
    checked = parse_summary(summary_bytes(candidate))
    assert checked.evidence_kind == "simulated_fixture" and checked.verification == "unverified"
    assert checked.trials[0].observations[0].counters.predicted_ms is None
    assert checked.trials[0].observations[1].counters.prompt_ms is None


@pytest.mark.parametrize("duration", ["prompt_ms", "predicted_ms"])
def test_phase_specific_counter_duration_must_still_match_full_trial(duration):
    candidate = producer_shape_fixture()
    # Change only the full snapshot. The metric's internally consistent rate
    # remains unchanged, so cross-record validation must detect the discrepancy.
    trial = candidate.trials[0]
    counters = trial.runtime_counters.model_copy(
        update={
            duration: getattr(trial.runtime_counters, duration) + 1,
        }
    )
    trial = trial.model_copy(update={"runtime_counters": counters})
    changed = candidate.model_copy(update={"trials": (trial, *candidate.trials[1:])})
    with pytest.raises(EvidenceError):
        summary_bytes(changed)


def retention_context():
    env, event = context()
    event["inputs"].update(retain_summary=True, summary_approval=policy.RETAIN_SUMMARY)
    value = policy.issue(env, event, API())
    env, event = context("execution_workflow", "101")
    event["inputs"] = {
        "authorization_run_id": "100",
        "confirmation": policy.EXECUTE,
        "retain_summary": True,
    }
    return env, event, value


def test_default_still_discards_and_retention_requires_two_explicit_acknowledgments():
    assert grant()["retention_mode"] == "discard"
    env, event, value = retention_context()
    assert policy.verify_execution(env, event, API(value)) == value
    for changed in (False, "false", None, 1, "yes"):
        event["inputs"]["retain_summary"] = changed
        with pytest.raises(policy.QualificationError):
            policy.verify_execution(env, event, API(value))
    event["inputs"]["retain_summary"] = True
    with pytest.raises(policy.QualificationError):
        policy.verify_execution(env, event, API(grant()))


@pytest.mark.parametrize(
    "retain,phrase",
    [
        (True, ""),
        (True, "yes"),
        (False, policy.RETAIN_SUMMARY),
        (1, policy.RETAIN_SUMMARY),
        ("yes", policy.RETAIN_SUMMARY),
    ],
)
def test_no_inferred_retention_or_missing_phrase(retain, phrase):
    env, event = context()
    event["inputs"].update(retain_summary=retain, summary_approval=phrase)
    with pytest.raises(policy.QualificationError):
        policy.issue(env, event, API())


def test_public_unknown_or_changed_visibility_denies_both_retention_gates():
    class PublicAPI(API):
        def verify_private_repository(self):
            raise policy.QualificationError("qualification_gate_rejected")

    env, event = context()
    event["inputs"].update(retain_summary=True, summary_approval=policy.RETAIN_SUMMARY)
    with pytest.raises(policy.QualificationError):
        policy.issue(env, event, PublicAPI())
    env, event, value = retention_context()
    with pytest.raises(policy.QualificationError):
        policy.verify_execution(env, event, PublicAPI(value))
    # Discard-only execution remains possible without retaining observations.
    env, event = context()
    assert policy.issue(env, event, PublicAPI())["retention_mode"] == "discard"


@pytest.mark.parametrize(
    "data",
    [
        {"id": policy.plan()["repository_id"], "private": False, "visibility": "public"},
        {"id": policy.plan()["repository_id"], "private": True},
        {"id": 1, "private": True, "visibility": "private"},
        {"id": policy.plan()["repository_id"], "private": 1, "visibility": "private"},
    ],
)
def test_private_artifact_permission_uses_server_visibility_not_workflow_snapshot(
    data, monkeypatch
):
    api = github.Github("TEST_ONLY_TOKEN")
    monkeypatch.setattr(api, "json", lambda suffix: data)
    with pytest.raises(policy.QualificationError):
        api.verify_private_repository()


def test_positive_server_private_check_uses_exact_repository(monkeypatch):
    api = github.Github("TEST_ONLY_TOKEN")
    calls = []

    def get(suffix):
        calls.append(suffix)
        return {"id": policy.plan()["repository_id"], "private": True, "visibility": "private"}

    monkeypatch.setattr(api, "json", get)
    api.verify_private_repository()
    assert calls == [""]


def test_schema_round_trip_never_promotes_fixture_or_unverified_reports():
    summary = parse_summary(summary_bytes(fixture_summary()))
    assert summary.evidence_kind == "simulated_fixture"
    assert summary.verification == "unverified"
    assert summary.publication == "not_approved" and summary.agent_uploads == "disabled"
    assert summary.source_schema_version == "0.2.0-m2"
    assert {m.unit for m in summary.trials[0].observations} == {"bytes", "ms", "tokens_per_second"}
    for label in ("measured_observation", "unverified_report"):
        data = summary.model_dump(mode="json")
        data["evidence_kind"] = label
        with pytest.raises(ValidationError):
            QualificationSummary.model_validate(data)


def test_fixture_cannot_enter_production_projection_or_staging(tmp_path):
    with pytest.raises(policy.QualificationError):
        evidence.project_report(fixture_report(), fixture_environment(), SHA)
    env, event, value = retention_context()
    env.update(RUNNER_TEMP=str(tmp_path), GITHUB_OUTPUT=str(tmp_path / "output"))
    with pytest.raises(policy.QualificationError):
        evidence.stage_summary(env, event, API(value), value, summary_bytes(fixture_summary()))
    assert not evidence.destination(env).exists() and not (tmp_path / "output").exists()


def test_discard_does_not_project_or_create_summary(tmp_path, monkeypatch):
    def forbidden(*args):
        pytest.fail("discard-only path must not project a summary")

    monkeypatch.setattr(evidence, "project_report", forbidden)
    evidence.retain_worker_summary(tmp_path, grant(), {"source_sha": SHA}, None, None)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "location", ["root", "environment", "trial", "metric", "counter", "runtime"]
)
@pytest.mark.parametrize(
    "key",
    [
        "prompt",
        "completion",
        "tokens",
        "token_ids",
        "model_path",
        "secret",
        "hostname",
        "serial_number",
        "actor",
        "run_id",
    ],
)
def test_nested_sensitive_fields_are_closed_even_when_they_look_innocuous(location, key):
    data = fixture_summary().model_dump(mode="json")
    targets = {
        "root": data,
        "environment": data["environment"],
        "trial": data["trials"][0],
        "metric": data["trials"][0]["observations"][0],
        "counter": data["trials"][0]["runtime_counters"],
        "runtime": data["trials"][0]["runtime"],
    }
    targets[location][key] = "PRIVATE_CANARY_NEVER_EXPORT"
    with pytest.raises(EvidenceError, match="^invalid_qualification_summary$"):
        parse_summary(policy.canonical(data))


@given(st.text(min_size=1, max_size=300))
def test_arbitrary_text_cannot_enter_any_environment_string_field(text):
    data = fixture_summary().model_dump(mode="json")
    data["environment"]["os"] = text
    if text == "ubuntu_24_04":
        assert parse_summary(policy.canonical(data))
    else:
        with pytest.raises(EvidenceError):
            parse_summary(policy.canonical(data))


def test_privacy_canary_rejected_in_every_string_leaf_of_the_wire_contract():
    data = fixture_summary().model_dump(mode="json")
    canary = "PRIVATE_SECRET /home/person/model.gguf hostname serial prompt completion token:42"

    def leaves(value, path=()):
        if isinstance(value, dict):
            for key, item in value.items():
                yield from leaves(item, (*path, key))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                yield from leaves(item, (*path, index))
        elif isinstance(value, str):
            yield path

    for path in leaves(data):
        changed = json.loads(json.dumps(data))
        parent = changed
        for key in path[:-1]:
            parent = parent[key]
        parent[path[-1]] = canary
        with pytest.raises(EvidenceError, match="^invalid_qualification_summary$"):
            parse_summary(policy.canonical(changed))


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(uncertainty_flags=[]),
        lambda d: d.update(schema_version="0.2.0-m2"),
        lambda d: d.update(verification="verified"),
        lambda d: d.update(comparison_eligibility="calibrated"),
        lambda d: d["trials"].pop(),
        lambda d: d["trials"][1].update(index=1),
        lambda d: d["trials"][0]["runtime_counters"].update(cache_n=1),
        lambda d: d["trials"][0]["runtime_counters"].update(predicted_n=129, decode_steps=128),
        lambda d: d["trials"][0]["observations"][0].update(value=999),
        lambda d: d["trials"][0]["observations"][0].update(unit="ms"),
        lambda d: d["trials"][0]["observations"][1].update(value=128),
        lambda d: d["trials"][0]["observations"][2].update(value=0),
        lambda d: d["trials"][0]["observations"][4].update(value=4097),
        lambda d: d["trials"][0]["observations"][4]["sampling"].update(missing_samples=1),
        lambda d: d["trials"][0]["observations"][4]["sampling"].update(maximum_gap_ms=101),
        lambda d: d["trials"][0]["observations"][4].update(quality_flags=[]),
        lambda d: d["trials"][0]["runtime"].update(effective_context_tokens=2048),
    ],
)
def test_scientific_and_version_mismatches_fail_closed(change):
    data = fixture_summary().model_dump(mode="json")
    change(data)
    with pytest.raises(EvidenceError):
        parse_summary(policy.canonical(data))


@pytest.mark.parametrize(
    "body",
    [
        b'{"schema_version":1,"schema_version":2}',
        b'{"value":NaN}',
        b'{"value":1e999}',
        b"[" * 1000 + b"]" * 1000,
        b"x" * (MAX_EVIDENCE_BYTES + 1),
    ],
)
def test_bounded_strict_json_errors_never_echo_inputs(body):
    with pytest.raises(EvidenceError, match="^invalid_qualification_summary$"):
        parse_summary(body)


def test_constructed_and_mutated_nested_models_are_revalidated():
    value = fixture_summary()
    bad = value.environment.model_copy(update={"os": "PRIVATE_SECRET_PATH"})
    with pytest.raises(EvidenceError):
        summary_bytes(value.model_copy(update={"environment": bad}))
    with pytest.raises(EvidenceError):
        summary_bytes(value.model_copy(update={"evidence_kind": "PRIVATE_SECRET"}))


def test_staging_rejects_expired_or_changed_approval_without_leaving_files(tmp_path):
    env, event, value = retention_context()
    env.update(RUNNER_TEMP=str(tmp_path), GITHUB_OUTPUT=str(tmp_path / "output"))
    for change in ({"expires_at": 1}, {"retention_mode": "discard"}, {"source_sha": "b" * 40}):
        with pytest.raises(policy.QualificationError):
            evidence.stage_summary(
                env, event, API(value | change), value, summary_bytes(fixture_summary())
            )
    assert list(tmp_path.iterdir()) == []


def test_postrun_handoff_approves_only_validated_bytes_and_private_destination(
    tmp_path, monkeypatch
):
    # A capability/transport double with NO numeric observations. Scientific
    # parsing is tested separately above; this cannot become benchmark evidence.
    env, event, value = retention_context()
    env.update(RUNNER_TEMP=str(tmp_path), GITHUB_OUTPUT=str(tmp_path / "output"))
    checked = SimpleNamespace(
        evidence_kind="measured_observation", source_commit=SHA, plan_sha256=policy.plan_digest()
    )
    marker = b"SYNTHETIC_HANDOFF_TEST_NO_MEASUREMENTS"
    monkeypatch.setattr(evidence, "parse_summary", lambda _: checked)
    monkeypatch.setattr(evidence, "summary_bytes", lambda _: marker)
    evidence.stage_summary(env, event, API(value), value, b"SYNTHETIC_INPUT")
    folder = evidence.destination(env)
    assert folder.stat().st_mode & 0o777 == 0o700
    path = folder / evidence.SUMMARY_NAME
    assert path.read_bytes() == marker and path.stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "output").read_text() == "evidence_ready=true\n"
    with pytest.raises(FileExistsError):
        evidence.stage_summary(env, event, API(value), value, b"SYNTHETIC_INPUT")


@pytest.mark.parametrize(
    "change",
    [
        {"source_commit": "b" * 40},
        {"plan_sha256": "b" * 64},
        {"evidence_kind": "unverified_report"},
    ],
)
def test_postrun_summary_binds_reviewed_source_plan_and_provenance(tmp_path, monkeypatch, change):
    env, event, value = retention_context()
    env.update(RUNNER_TEMP=str(tmp_path), GITHUB_OUTPUT=str(tmp_path / "output"))
    checked = SimpleNamespace(
        **(
            {
                "evidence_kind": "measured_observation",
                "source_commit": SHA,
                "plan_sha256": policy.plan_digest(),
            }
            | change
        )
    )
    monkeypatch.setattr(evidence, "parse_summary", lambda _: checked)
    with pytest.raises(policy.QualificationError):
        evidence.stage_summary(env, event, API(value), value, b"SYNTHETIC_INPUT_NO_MEASUREMENTS")
    assert list(tmp_path.iterdir()) == []


def test_failed_handoff_removes_staging_and_does_not_emit_ready_signal(tmp_path, monkeypatch):
    env, event, value = retention_context()
    env.update(RUNNER_TEMP=str(tmp_path), GITHUB_OUTPUT=str(tmp_path / "missing/output"))
    checked = SimpleNamespace(
        evidence_kind="measured_observation", source_commit=SHA, plan_sha256=policy.plan_digest()
    )
    monkeypatch.setattr(evidence, "parse_summary", lambda _: checked)
    monkeypatch.setattr(evidence, "summary_bytes", lambda _: b"SYNTHETIC_HANDOFF_NO_MEASUREMENTS")
    with pytest.raises(FileNotFoundError):
        evidence.stage_summary(env, event, API(value), value, b"SYNTHETIC_INPUT")
    assert list(tmp_path.iterdir()) == []


def test_secure_writer_never_clobbers_follows_symlinks_or_uses_public_permissions(tmp_path):
    path = tmp_path / "summary"
    evidence.private_write(path, b"TEST_ONLY_NOT_MEASUREMENT")
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        evidence.private_write(path, b"overwrite")
    link = tmp_path / "link"
    link.symlink_to(path)
    with pytest.raises(FileExistsError):
        evidence.private_write(link, b"overwrite")
    assert path.read_bytes() == b"TEST_ONLY_NOT_MEASUREMENT"


def test_worker_reader_is_bounded_credential_free_and_does_not_log(monkeypatch, capsys):
    calls = []

    def run(argv, **kwargs):
        calls.append((argv, kwargs))
        return SimpleNamespace(returncode=0, stdout=b"TEST_ONLY_NOT_MEASUREMENT")

    monkeypatch.setattr(resources.subprocess, "run", run)
    assert resources.read_worker_summary(policy.ROOT) == b"TEST_ONLY_NOT_MEASUREMENT"
    argv, kwargs = calls[0]
    assert kwargs["timeout"] == 5 and kwargs["env"] == {"PATH": "/usr/bin:/bin", "LANG": "C"}
    assert "-I" in argv and resources.SUMMARY_READER in argv
    assert "O_NOFOLLOW" in resources.SUMMARY_READER and "S_ISREG" in resources.SUMMARY_READER
    assert capsys.readouterr().out == ""


def test_environment_collection_drops_kernel_suffixes_and_never_collects_hostname(monkeypatch):
    from pathlib import Path

    monkeypatch.setattr(
        worker.platform, "freedesktop_os_release", lambda: {"ID": "ubuntu", "VERSION_ID": "24.04"}
    )
    monkeypatch.setattr(worker.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(worker.platform, "system", lambda: "Linux")
    monkeypatch.setattr(worker.platform, "release", lambda: "6.8.0-SECRET_HOST_CANARY+private")
    monkeypatch.setattr(worker.platform, "node", lambda: pytest.fail("hostname must not be read"))
    monkeypatch.setattr(worker.os, "sched_getaffinity", lambda _: {0, 1})
    monkeypatch.setattr(worker.os, "sysconf", lambda _: 4096)
    monkeypatch.setattr(worker.time, "get_clock_info", lambda _: SimpleNamespace(resolution=1e-9))
    files = {
        "/proc/self/cgroup": "0::/test-only\n",
        "memory.max": "3221225472",
        "memory.swap.max": "0",
        "cpu.max": "100000 100000",
        "pids.max": "128",
    }
    monkeypatch.setattr(Path, "read_text", lambda p: files.get(str(p), files.get(p.name)))
    monkeypatch.setattr(Path, "iterdir", lambda p: [Path("lo")])
    data = worker.environment_checks()
    assert data["kernel"] == {"major": 6, "minor": 8, "patch": 0}
    assert "SECRET" not in json.dumps(data)
    QualificationEnvironment.model_validate(data)


def test_schema_has_closed_objects_and_is_separate_from_historical_reports():
    from lahl_benchmark_schema import LocalReport

    schema = QualificationSummary.model_json_schema()

    def check(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node.get("additionalProperties") is False
            for value in node.values():
                check(value)
        elif isinstance(node, list):
            for value in node:
                check(value)

    check(schema)
    assert LocalReport.model_json_schema()["properties"]["schema_version"]["enum"] == [
        "0.2.0-m1",
        "0.2.0-m2",
    ]
    assert "run_id" not in schema["properties"] and "hardware" not in schema["properties"]
    assert math.isfinite(fixture_summary().trials[0].observations[0].value)
