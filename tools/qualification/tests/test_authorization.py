"""Test-only GitHub provenance doubles, NEVER real approval/execution records."""

import io
import zipfile

import pytest

from tools.qualification import github, policy

SHA = "a" * 40  # TEST-ONLY source identity, not a repository qualification claim.


class API:
    def __init__(self, grant=None, history=()):
        self.approval = grant
        self.history = history

    def verify_current(self, current, sha, workflow, actor):
        assert current in {"100", "101"} and sha == SHA and actor == "HoneyChainX"

    def verify_maintainer(self, actor):
        assert actor == "HoneyChainX"

    def verify_private_repository(self):
        pass  # TEST-ONLY private-repository response, never a server assertion.

    def authorization_run(self, current, sha):
        assert current == "100" and sha == SHA
        return {"actor": {"login": "HoneyChainX"}}

    def grant(self, current):
        return self.approval

    def execution_runs(self):
        return self.history


def context(workflow="authorization_workflow", current="100"):
    p = policy.plan()
    env = {
        "GITHUB_ACTIONS": "true",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_REPOSITORY": p["repository"],
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_RUN_ID": current,
        "GITHUB_SHA": SHA,
        "GITHUB_ACTOR": "HoneyChainX",
        "GITHUB_TRIGGERING_ACTOR": "HoneyChainX",
        "GITHUB_ACTOR_ID": "188934013",
        "RUNNER_OS": "Linux",
        "RUNNER_ARCH": "X64",
        "GITHUB_WORKFLOW_REF": p["repository"] + "/" + p[workflow] + "@refs/heads/main",
    }
    event = {
        "repository": {"id": p["repository_id"]},
        "sender": {"id": 188934013},
        "inputs": {
            "source_sha": SHA,
            "plan_sha256": policy.plan_digest(),
            "approval": policy.AUTHORIZE,
            "acknowledge_billing": True,
        },
    }
    return env, event


def grant():
    env, event = context()
    return policy.issue(env, event, API())


def test_explicit_approval_has_exact_closed_scope_and_expires():
    env, event = context()
    value = policy.issue(env, event, API(), now=1000)
    assert value["source_sha"] == SHA and value["plan_sha256"] == policy.plan_digest()
    assert value["authorization_run_id"] == "100"
    assert value["expires_at"] == 4600
    assert policy.validate_grant(value, SHA, "100", now=4599) == value
    for now in (999, 4600):
        with pytest.raises(policy.QualificationError):
            policy.validate_grant(value, SHA, "100", now=now)


@pytest.mark.parametrize(
    "key,value",
    [
        ("GITHUB_EVENT_NAME", "push"),
        ("GITHUB_EVENT_NAME", "pull_request"),
        ("GITHUB_EVENT_NAME", "workflow_run"),
        ("GITHUB_EVENT_NAME", "schedule"),
        ("GITHUB_REF", "refs/heads/feat/evil"),
        ("GITHUB_RUN_ATTEMPT", "2"),
        ("GITHUB_REPOSITORY", "fork/repo"),
        ("GITHUB_SHA", "main"),
        ("GITHUB_ACTOR", "github-actions[bot]"),
        ("GITHUB_TRIGGERING_ACTOR", "someone-else"),
        ("GITHUB_ACTOR_ID", "1"),
        ("RUNNER_DEBUG", "1"),
        ("RUNNER_ARCH", "ARM64"),
        ("GITHUB_WORKFLOW_REF", "wrong-workflow"),
    ],
)
def test_no_automatic_event_fork_rerun_bot_debug_or_unreviewed_ref_can_approve(key, value):
    env, event = context()
    env[key] = value
    with pytest.raises(policy.QualificationError):
        policy.issue(env, event, API())


@pytest.mark.parametrize(
    "key,value",
    [
        ("approval", ""),
        ("approval", "yes"),
        ("approval", True),
        ("acknowledge_billing", False),
        ("acknowledge_billing", 1),
        ("source_sha", "b" * 40),
        ("plan_sha256", "c" * 64),
    ],
)
def test_missing_or_changed_human_acknowledgment_cannot_authorize(key, value):
    env, event = context()
    event["inputs"][key] = value
    with pytest.raises(policy.QualificationError):
        policy.issue(env, event, API())


@pytest.mark.parametrize(
    "key,value",
    [
        ("source_sha", "b" * 40),
        ("plan_sha256", "b" * 64),
        ("repository", "fork/repo"),
        ("approver", "bot"),
        ("authorization_run_id", "99"),
        ("expires_at", 10**12),
        ("issued_at", True),
        ("raw_log", "PRIVATE_SECRET"),
    ],
)
def test_mutated_unknown_or_overbroad_grant_is_rejected(key, value):
    data = grant()
    data[key] = value
    with pytest.raises(policy.QualificationError):
        policy.validate_grant(data, SHA, "100")


def test_two_manual_actions_required_and_current_attempt_can_only_consume_once():
    value = grant()
    env, event = context("execution_workflow", "101")
    event["inputs"] = {"authorization_run_id": "100", "confirmation": policy.EXECUTE}
    assert policy.verify_execution(env, event, API(value)) == value
    for status in ("completed", "in_progress", "queued", "cancelled"):
        earlier = {"id": 100, "display_title": policy.execution_title("100"), "status": status}
        with pytest.raises(policy.QualificationError, match="authorization_already_consumed"):
            policy.verify_execution(env, event, API(value, [earlier]))
    event["inputs"]["confirmation"] = ""
    with pytest.raises(policy.QualificationError):
        policy.verify_execution(env, event, API(value))


@pytest.mark.parametrize("value", ["", "0", "1/../../", "$(whoami)", "1\n2", 100, True])
def test_run_ids_are_not_shell_paths_urls_or_coercible(value):
    with pytest.raises(policy.QualificationError):
        policy.run_id(value)


def record():
    return {
        "event": "workflow_dispatch",
        "run_attempt": 1,
        "head_branch": "main",
        "head_sha": SHA,
        "path": policy.plan()["authorization_workflow"],
        "repository": {"id": policy.plan()["repository_id"]},
        "head_repository": {"id": policy.plan()["repository_id"]},
        "actor": {"login": "HoneyChainX"},
        "triggering_actor": {"login": "HoneyChainX"},
        "status": "completed",
        "conclusion": "success",
    }


@pytest.mark.parametrize(
    "change",
    [
        {"event": "pull_request"},
        {"run_attempt": 2},
        {"head_branch": "feature"},
        {"head_sha": "b" * 40},
        {"path": "evil.yml"},
        {"status": "cancelled"},
        {"conclusion": "failure"},
        {"head_repository": {"id": 1}},
    ],
)
def test_server_side_run_provenance_is_not_inferred_from_env(change, monkeypatch):
    api = github.Github("TEST_ONLY_TOKEN")
    monkeypatch.setattr(api, "json", lambda suffix: record() | change)
    with pytest.raises(policy.QualificationError):
        api.authorization_run("100", SHA)


def test_read_only_collaborator_check_requires_maintainer_identity(monkeypatch):
    api = github.Github("TEST_ONLY_TOKEN")
    monkeypatch.setattr(
        api, "json", lambda suffix: {"role_name": "write", "user": {"id": 188934013}}
    )
    with pytest.raises(policy.QualificationError):
        api.verify_maintainer("HoneyChainX")


def zipped(name="authorization.json", body=b"{}"):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, body)
    return output.getvalue()


@pytest.mark.parametrize(
    "name,body",
    [("../escape.json", b"{}"), ("report.json", b"{}"), ("authorization.json", b"x" * 8193)],
)
def test_artifact_paths_attachments_and_zip_bombs_cannot_be_extracted(name, body):
    with pytest.raises(policy.QualificationError):
        github.unpack_grant(zipped(name, body))


def test_auth_artifact_is_small_json_only():
    data = grant()
    assert github.unpack_grant(zipped(body=policy.canonical(data))) == data


def test_history_inspection_is_bounded_and_fails_closed(monkeypatch):
    api = github.Github("TEST_ONLY_TOKEN")
    monkeypatch.setattr(api, "json", lambda suffix: {"workflow_runs": [{"id": 1}] * 100})
    with pytest.raises(policy.QualificationError):
        list(api.execution_runs())


def test_github_token_is_never_forwarded_to_artifact_cdn(monkeypatch):
    import hashlib

    body = zipped(body=policy.canonical(grant()))
    api = github.Github("SECRET_GITHUB_TOKEN_CANARY")
    item = {
        "id": 1,
        "name": policy.ARTIFACT,
        "expired": False,
        "size_in_bytes": len(body),
        "digest": "sha256:" + hashlib.sha256(body).hexdigest(),
    }
    monkeypatch.setattr(api, "json", lambda suffix: {"total_count": 1, "artifacts": [item]})
    monkeypatch.setattr(
        api,
        "get",
        lambda *args, **kwargs: "https://example.blob.core.windows.net/private-signed-url",
    )
    calls = []

    def fetch(url, **kwargs):
        calls.append(kwargs)
        return body

    monkeypatch.setattr(github, "read_url", fetch)
    assert api.grant("100")["source_sha"] == SHA
    assert calls == [{"limit": 16384}]


@pytest.mark.parametrize(
    "location",
    [
        "https://evil.invalid/private",
        "http://example.blob.core.windows.net/file",
        "https://user:secret@example.blob.core.windows.net/file",
    ],
)
def test_artifact_redirect_cannot_expose_tokens_or_follow_arbitrary_urls(location, monkeypatch):
    api = github.Github("SECRET_TOKEN")
    monkeypatch.setattr(
        api,
        "json",
        lambda suffix: {
            "total_count": 1,
            "artifacts": [
                {"id": 1, "name": policy.ARTIFACT, "expired": False, "size_in_bytes": 10}
            ],
        },
    )
    monkeypatch.setattr(api, "get", lambda *args, **kwargs: location)
    with pytest.raises(policy.QualificationError):
        api.grant("100")
