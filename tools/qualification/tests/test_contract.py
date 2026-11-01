"""Workflow, artifact, resource and trusted-UI tests; all input data is test-only."""

import copy
import hashlib
import io
from dataclasses import replace
from types import SimpleNamespace

import pytest
import yaml

from tools.qualification import acquire, policy, resources, worker
from tools.qualification.__main__ import main

from .test_authorization import SHA, grant


def workflow(name):
    return yaml.load((policy.ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)


def test_manual_workflows_are_not_ci_benchmark_triggers_and_have_read_only_permissions():
    for name in ("m2-qualification-authorize.yml", "m2-qualification.yml"):
        data = workflow(name)
        assert set(data["on"]) == {"workflow_dispatch"}
        assert data["permissions"] == {"contents": "read", "actions": "read"}
        assert data["concurrency"]["cancel-in-progress"] == "false"
        assert data["concurrency"]["group"] in {
            "m2-qualification-authorization",
            "m2-qualification-execution",
        }
        for job in data["jobs"].values():
            assert job["runs-on"] == "ubuntu-24.04"
            assert "vars.M2_QUALIFICATION_ENABLED == 'true'" in job["if"]
            assert "github.ref == 'refs/heads/main'" in job["if"]
            for step in job["steps"]:
                if "uses" in step:
                    action, sha = step["uses"].split("@")
                    assert len(sha) == 40 and all(c in "0123456789abcdef" for c in sha)
                assert "${{ inputs." not in step.get("run", "")


def test_authorization_never_executes_and_only_approved_private_summary_can_transfer():
    auth = workflow("m2-qualification-authorize.yml")
    inputs = auth["on"]["workflow_dispatch"]["inputs"]
    assert inputs["acknowledge_billing"]["default"] == "false"
    assert "default" not in inputs["approval"] and "default" not in inputs["source_sha"]
    steps = auth["jobs"]["authorize"]["steps"]
    assert not any(
        "acquire" in step.get("run", "") or "execute" in step.get("run", "") for step in steps
    )
    uploads = [
        step for step in steps if step.get("uses", "").startswith("actions/upload-artifact@")
    ]
    assert len(uploads) == 1 and uploads[0]["with"]["path"].endswith("/authorization.json")
    assert uploads[0]["with"]["retention-days"] == "1"
    execution = workflow("m2-qualification.yml")
    steps = execution["jobs"]["qualify"]["steps"]
    uploads = [s for s in steps if "upload-artifact" in s.get("uses", "")]
    assert len(uploads) == 1
    upload = uploads[0]
    assert upload["if"] == (
        "steps.execute.outputs.evidence_ready == 'true' && inputs.retain_summary == true "
        "&& github.event.repository.private == true"
    )
    assert upload["with"]["path"] == (
        "${{ runner.temp }}/m2-private-evidence/sanitized-summary.json"
    )
    assert upload["with"]["retention-days"] == "1"
    assert upload["with"]["if-no-files-found"] == "error"
    for data in (auth, execution):
        assert data["on"]["workflow_dispatch"]["inputs"]["retain_summary"]["default"] == "false"
    assert not any("workflow_dispatch" in step.get("run", "") for step in steps)
    assert steps[-1]["if"] == "always()" and steps[-1]["run"].endswith(" cleanup")
    assert int(execution["jobs"]["qualify"]["timeout-minutes"]) == 30


def test_official_pins_are_exact_public_artifact_metadata_not_benchmark_fixtures():
    p = policy.plan()
    assert p["llama_commit"] == "8642541b255bfb5dc39cd351a178be09013a55d6"
    assert p["model"]["repository"] == "Qwen/Qwen2.5-0.5B-Instruct-GGUF"
    assert p["model"]["filename"] == "qwen2.5-0.5b-instruct-q4_k_m.gguf"
    assert p["model"]["revision"] == "9217f5db79a29953eb74d5343926648285ec7e67"
    assert (
        p["model"]["sha256"] == "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
    )
    assert p["model"]["bytes"] == 491400032 and p["model"]["license"] == "Apache-2.0"
    assert p["uploads"] == "disabled"
    assert p["benchmark"]["settings"]["trials"] == 3


def tiny_model(monkeypatch):
    # Intentionally NOT a real model/license. Used solely to exercise bounded I/O.
    p = copy.deepcopy(policy.plan())
    body = b"GGUF-TEST-DOUBLE-NOT-MODEL-DATA"
    p["model"]["bytes"] = len(body)
    p["model"]["sha256"] = hashlib.sha256(body).hexdigest()
    monkeypatch.setattr(acquire, "plan", lambda: p)
    return p, body


class Response(io.BytesIO):
    pass


@pytest.mark.parametrize("kind", ["oversize", "wrong_hash", "truncated"])
def test_model_size_and_digest_fail_before_any_execution(tmp_path, monkeypatch, kind):
    p, body = tiny_model(monkeypatch)
    data = {"oversize": body + b"EXTRA", "wrong_hash": b"X" * len(body), "truncated": body[:-1]}[
        kind
    ]
    opener = SimpleNamespace(open=lambda *args, **kwargs: Response(data))
    with pytest.raises(policy.QualificationError):
        acquire.download_model(
            "https://huggingface.co/public", tmp_path / "model.gguf", opener=opener
        )
    assert list(tmp_path.iterdir()) == []


def test_verified_download_remains_acquisition_only(tmp_path, monkeypatch):
    p, body = tiny_model(monkeypatch)
    opener = SimpleNamespace(open=lambda *args, **kwargs: Response(body))
    target = tmp_path / "model.gguf"
    acquire.download_model("https://huggingface.co/public", target, opener=opener)
    assert target.read_bytes() == body and target.stat().st_mode & 0o777 == 0o600


def test_license_revision_filename_lfs_and_pointer_all_gate_model_acceptance(monkeypatch):
    p, body = tiny_model(monkeypatch)
    license_bytes, readme = b"TEST-ONLY LICENSE", b"TEST-ONLY MODEL CARD"
    m = p["model"]
    m["license_sha256"] = hashlib.sha256(license_bytes).hexdigest()
    m["readme_sha256"] = hashlib.sha256(readme).hexdigest()
    pointer = (
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{m['sha256']}\nsize {m['bytes']}\n"
    ).encode()
    metadata = {
        "sha": m["revision"],
        "private": False,
        "gated": False,
        "cardData": {"license": "apache-2.0"},
        "siblings": [
            {
                "rfilename": m["filename"],
                "size": m["bytes"],
                "lfs": {"size": m["bytes"], "sha256": m["sha256"]},
            }
        ],
    }
    acquire.model_metadata(metadata, license_bytes, readme, pointer)
    for mutate in (
        lambda d: d.update(sha="main"),
        lambda d: d.update(gated=True),
        lambda d: d["cardData"].update(license="unknown"),
        lambda d: d["siblings"][0].update(rfilename="another.gguf"),
        lambda d: d["siblings"][0]["lfs"].update(sha256="0" * 64),
    ):
        changed = copy.deepcopy(metadata)
        mutate(changed)
        with pytest.raises(policy.QualificationError):
            acquire.model_metadata(changed, license_bytes, readme, pointer)
    with pytest.raises(policy.QualificationError):
        acquire.model_metadata(metadata, license_bytes + b"changed", readme, pointer)
    with pytest.raises(policy.QualificationError):
        acquire.model_metadata(
            metadata, license_bytes, readme, pointer.replace(b"sha256", b"sha512")
        )


@pytest.mark.parametrize(
    "url",
    [
        "http://huggingface.co/file",
        "https://huggingface.co.evil.invalid/file",
        "file:///private",
        "https://user:SECRET@huggingface.co/file",
    ],
)
def test_public_download_cannot_contact_arbitrary_hosts_or_credentials(url):
    with pytest.raises(policy.QualificationError):
        acquire.public_response(url)


def test_source_build_recipe_is_cpu_only_and_network_isolated():
    flags = policy.plan()["cmake_flags"]
    for value in (
        "-DBUILD_SHARED_LIBS=OFF",
        "-DLLAMA_USE_PREBUILT_UI=OFF",
        "-DLLAMA_CONNECT=OFF",
        "-DGGML_NATIVE=OFF",
        "-DGGML_CUDA=OFF",
        "-DLLAMA_OPENSSL=OFF",
    ):
        assert value in flags
    env = {"GITHUB_RUN_ID": "100", "RUNNER_TEMP": "/tmp/test-only"}
    for stage in ("build", "run"):
        argv = resources.systemd_command(
            env, stage, ["/usr/bin/true"], directory="/trusted", writable="/bounded/work"
        )
        assert "--property=PrivateNetwork=yes" in argv
        assert "--property=NoNewPrivileges=yes" in argv
        assert "--property=MemorySwapMax=0" in argv
        assert "--property=KillMode=control-group" in argv
        assert "--property=StandardOutput=null" in argv and "--property=StandardError=null" in argv
        assert "--property=ProtectSystem=strict" in argv
        assert "/usr/bin/env" in argv and "-i" in argv
        assert any(item.startswith("--property=MemoryMax=") for item in argv)
        assert any(item.startswith("--property=RuntimeMaxSec=") for item in argv)


def test_one_use_ui_binds_actual_files_and_does_not_simulate_terminal_input():
    from lahl_benchmark.private import Limits, PrivateRunSpec
    from lahl_benchmark_schema import RunSettings

    p = policy.plan()
    limits = Limits(
        **{
            k: p["limits"][k]
            for k in (
                "startup_seconds",
                "request_seconds",
                "session_seconds",
                "shutdown_seconds",
                "reap_seconds",
            )
        }
    )
    spec = PrivateRunSpec(
        "TEST_ONLY_NEVER_EXECUTED",
        "TEST_ONLY_NEVER_OPENED",
        RunSettings(),
        limits,
        adapter="llama_cpp_v080_cpu",
    )
    calls = []
    controller = SimpleNamespace(
        approve=lambda value, confirmed: calls.append("approve") or object(),
        run=lambda value, approval: "TEST_ONLY_NOT_A_REPORT",
    )
    permit = worker.OneUseRun(grant(), SHA, spec)
    assert permit.run(controller, spec) == "TEST_ONLY_NOT_A_REPORT"
    with pytest.raises(policy.QualificationError):
        permit.run(controller, spec)
    second = worker.OneUseRun(grant(), SHA, spec)
    with pytest.raises(policy.QualificationError):
        second.run(controller, replace(spec, model="CHANGED_TEST_ONLY"))
    assert calls == ["approve"]


def test_test_double_reports_cannot_qualify_as_real_observations():
    fake = SimpleNamespace(test_only=True, evidence="none")
    with pytest.raises(policy.QualificationError):
        worker.real_report_checks(fake)


def test_network_errors_never_print_tokens_signed_urls_or_private_exception_text(
    monkeypatch, capsys
):
    monkeypatch.setenv("GH_TOKEN", "SECRET_TOKEN_CANARY")
    monkeypatch.setenv("GITHUB_EVENT_PATH", "PRIVATE_PATH_CANARY")
    assert main(["verify"]) == 2
    result = capsys.readouterr()
    assert result.err == "qualification_failed_closed\n" and result.out == ""
