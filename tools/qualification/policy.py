"""Closed authorization scope. A workflow grant is never interactive CLI consent."""

import hashlib
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = Path(__file__).with_name("plan.json")
AUTHORIZE = "APPROVE_ONE_M2_CPU_QUALIFICATION"
EXECUTE = "EXECUTE_APPROVED_ONE_M2_RUN"
RETAIN_SUMMARY = "RETAIN_ONE_DAY_PRIVATE_SANITIZED_SUMMARY"
ARTIFACT = "m2-qualification-authorization"


class QualificationError(ValueError):
    """Static reason only; no exceptions, tokens, paths, or observations in logs."""


def require(condition):
    if not condition:
        raise QualificationError("qualification_gate_rejected")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def plan():
    return json.loads(PLAN_PATH.read_bytes())


def plan_digest():
    return hashlib.sha256(canonical(plan())).hexdigest()


def run_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value) is not None)
    return value


def retention_input(inputs):
    value = inputs.get("retain_summary", False)
    require(type(value) is bool or type(value) is str and value in {"true", "false"})
    return value is True or value == "true"


def context(environ, event, workflow):
    p = plan()
    require(environ.get("GITHUB_ACTIONS") == "true")
    require(environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch")
    require(environ.get("GITHUB_REPOSITORY") == p["repository"])
    require(event.get("repository", {}).get("id") == p["repository_id"])
    require(environ.get("GITHUB_REF") == "refs/heads/" + p["branch"])
    require(environ.get("GITHUB_RUN_ATTEMPT") == "1")
    require(
        environ.get("GITHUB_WORKFLOW_REF") == p["repository"] + "/" + workflow + "@refs/heads/main"
    )
    require(environ.get("RUNNER_OS") == "Linux" and environ.get("RUNNER_ARCH") == "X64")
    require(environ.get("RUNNER_DEBUG", "0") != "1")
    require(environ.get("ACTIONS_STEP_DEBUG", "false").lower() != "true")
    actor = environ.get("GITHUB_ACTOR")
    require(actor in p["maintainers"])
    require(environ.get("GITHUB_TRIGGERING_ACTOR") == actor)
    require(environ.get("GITHUB_ACTOR_ID") == str(p["maintainers"][actor]))
    require(event.get("sender", {}).get("id") == p["maintainers"][actor])
    sha = environ.get("GITHUB_SHA", "")
    require(re.fullmatch(r"[0-9a-f]{40}", sha) is not None)
    return actor, sha, run_id(environ.get("GITHUB_RUN_ID"))


def issue(environ, event, api, now=None):
    p = plan()
    actor, sha, current = context(environ, event, p["authorization_workflow"])
    inputs = event.get("inputs", {})
    require(inputs.get("approval") == AUTHORIZE)
    require(
        inputs.get("acknowledge_billing") is True or inputs.get("acknowledge_billing") == "true"
    )
    require(inputs.get("source_sha") == sha and inputs.get("plan_sha256") == plan_digest())
    api.verify_current(current, sha, p["authorization_workflow"], actor)
    api.verify_maintainer(actor)
    retain = retention_input(inputs)
    require(inputs.get("summary_approval", "") == (RETAIN_SUMMARY if retain else ""))
    if retain:
        api.verify_private_repository()
    issued = int(time.time() if now is None else now)
    return {
        "version": p["version"],
        "repository": p["repository"],
        "source_sha": sha,
        "plan_sha256": plan_digest(),
        "approver": actor,
        "authorization_run_id": current,
        "issued_at": issued,
        "expires_at": issued + p["authorization_lifetime_seconds"],
        "retention_mode": "private_summary_v1" if retain else "discard",
    }


def validate_grant(grant, source_sha, authorization_id, *, now=None):
    require(
        type(grant) is dict
        and set(grant)
        == {
            "version",
            "repository",
            "source_sha",
            "plan_sha256",
            "approver",
            "authorization_run_id",
            "issued_at",
            "expires_at",
            "retention_mode",
        }
    )
    p = plan()
    require(grant["retention_mode"] in {"discard", "private_summary_v1"})
    require(grant["version"] == p["version"] and grant["repository"] == p["repository"])
    require(grant["source_sha"] == source_sha and grant["plan_sha256"] == plan_digest())
    require(
        grant["approver"] in p["maintainers"] and grant["authorization_run_id"] == authorization_id
    )
    require(type(grant["issued_at"]) is int and type(grant["expires_at"]) is int)
    require(grant["expires_at"] - grant["issued_at"] == p["authorization_lifetime_seconds"])
    now = time.time() if now is None else now
    require(grant["issued_at"] <= now < grant["expires_at"])
    return grant


def verify_execution(environ, event, api, now=None):
    p = plan()
    actor, sha, current = context(environ, event, p["execution_workflow"])
    inputs = event.get("inputs", {})
    require(inputs.get("confirmation") == EXECUTE)
    authorization = run_id(inputs.get("authorization_run_id"))
    require(int(authorization) < int(current))
    api.verify_current(current, sha, p["execution_workflow"], actor)
    api.verify_maintainer(actor)
    record = api.authorization_run(authorization, sha)
    grant = validate_grant(api.grant(authorization), sha, authorization, now=now)
    require(retention_input(inputs) == (grant["retention_mode"] == "private_summary_v1"))
    if grant["retention_mode"] == "private_summary_v1":
        api.verify_private_repository()
    require(record["actor"]["login"] == grant["approver"])
    api.verify_maintainer(grant["approver"])
    # Workflow-wide concurrency serializes consumers. ANY earlier attempt burns
    # the grant, including cancellation/failure; re-runs are independently refused.
    for prior in api.execution_runs():
        if prior["id"] < int(current) and prior.get("display_title") == execution_title(
            authorization
        ):
            raise QualificationError("authorization_already_consumed")
    return grant


def execution_title(authorization):
    return "M2 qualification / authorization " + run_id(authorization)
