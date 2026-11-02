"""Manual-only qualification entry points. Generic failures never disclose raw data."""

import json
import os
import shutil
import sys
from pathlib import Path

from . import acquire, resources
from .github import Github
from .policy import (
    ROOT,
    canonical,
    issue,
    plan,
    plan_digest,
    require,
    validate_grant,
    verify_execution,
)


def grant_path():
    return Path(os.environ["RUNNER_TEMP"]) / "lahl-m2-authorization.json"


def local_grant():
    grant = json.loads(grant_path().read_bytes())
    return validate_grant(grant, os.environ["GITHUB_SHA"], grant["authorization_run_id"])


def event():
    path = Path(os.environ["GITHUB_EVENT_PATH"])
    require(path.stat().st_size <= 1_048_576)
    return json.loads(path.read_bytes())


def sealed_inputs(root, grant):
    data = root / "data"
    require((data / "build.json").is_file())
    receipt = json.loads((data / "build.json").read_bytes())
    require(set(receipt) == {"llama_commit", "binary_sha256", "model_sha256"})
    require(receipt["llama_commit"] == plan()["llama_commit"])
    require(receipt["model_sha256"] == plan()["model"]["sha256"])
    receipt.update(source_sha=grant["source_sha"], plan_sha256=plan_digest())
    frozen = data / "freeze-staging"
    frozen.mkdir(mode=0o700)
    for source, target in (
        (data / "build/bin/llama-server", frozen / "llama-server"),
        (data / plan()["model"]["filename"], frozen / plan()["model"]["filename"]),
    ):
        shutil.move(source, target)
    (frozen / "authorization.json").write_bytes(canonical(grant))
    (frozen / "build.json").write_bytes(canonical(receipt))
    resources.quiet(["/usr/bin/sudo", "-n", "/usr/bin/mv", str(frozen), str(root / "frozen")])
    resources.quiet(
        ["/usr/bin/sudo", "-n", "/usr/bin/chown", "-R", "root:root", str(root / "frozen")]
    )
    resources.quiet(["/usr/bin/sudo", "-n", "/usr/bin/chmod", "0555", str(root / "frozen")])
    for path in (root / "frozen").iterdir():
        resources.quiet(
            [
                "/usr/bin/sudo",
                "-n",
                "/usr/bin/chmod",
                "0555" if path.name == "llama-server" else "0444",
                str(path),
            ]
        )


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        require(len(argv) >= 1)
        operation = argv[0]
        if operation == "plan":
            print(plan_digest())
            return 0
        if operation == "worker":
            from .worker import worker

            require(len(argv) == 2)
            worker(Path(argv[1]))
            return 0
        if operation in {"acquire-in-scope", "build-in-scope"}:
            require(len(argv) == 2)
            data = Path(argv[1])
            if operation == "acquire-in-scope":
                acquire.acquire(data)
            else:
                (data / "build.json").write_bytes(canonical(acquire.build(data)))
            return 0
        require(len(argv) == 1)
        if operation == "authorize":
            grant = issue(os.environ, event(), Github(os.environ["GH_TOKEN"]))
            destination = Path(os.environ["RUNNER_TEMP"]) / "m2-authorization"
            destination.mkdir(mode=0o700)
            (destination / "authorization.json").write_bytes(canonical(grant))
            print("one_run_authorization_issued_no_execution")
            return 0
        if operation == "verify":
            grant = verify_execution(os.environ, event(), Github(os.environ["GH_TOKEN"]))
            fd = os.open(grant_path(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(canonical(grant))
            print("one_run_authorization_verified")
            return 0
        if operation == "cleanup":
            try:
                resources.cleanup(os.environ)
            finally:
                grant_path().unlink(missing_ok=True)
                shutil.rmtree(
                    Path(os.environ["RUNNER_TEMP"]) / "m2-private-evidence", ignore_errors=True
                )
            return 0
        grant = local_grant()
        root = resources.scratch(os.environ)
        if operation == "workspace":
            resources.prepare_space(os.environ)
            return 0
        if operation in {"acquire", "build"}:
            stage = operation
            command = [
                "/usr/bin/python3",
                "-m",
                "tools.qualification",
                stage + "-in-scope",
                str(root / "data"),
            ]
            resources.quiet(
                resources.systemd_command(
                    os.environ, stage, command, directory=ROOT, writable=root / "data"
                ),
                timeout=plan()["limits"][stage + "_seconds"] + 20,
            )
            print(stage + "_verified")
            return 0
        if operation == "execute":
            # Re-check server provenance/main/expiry immediately before consumption.
            fresh = verify_execution(os.environ, event(), Github(os.environ["GH_TOKEN"]))
            require(fresh == grant)
            sealed_inputs(root, fresh)
            resources.work_owner(root)
            command = [
                str(root / "data/venv/bin/python"),
                "-m",
                "tools.qualification",
                "worker",
                str(root),
            ]
            resources.quiet(
                resources.systemd_command(
                    os.environ, "run", command, directory=ROOT, writable=root / "data/work"
                ),
                timeout=plan()["limits"]["run_seconds"] + 20,
            )
            resources.verify_status(root / "data/work/status", b"qualification_checks_passed\n")
            if grant["retention_mode"] == "private_summary_v1":
                from .evidence import stage_summary

                stage_summary(
                    os.environ,
                    event(),
                    Github(os.environ["GH_TOKEN"]),
                    grant,
                    resources.read_worker_summary(root),
                )
                print("qualification_checks_passed_private_summary_ready")
            else:
                print("qualification_checks_passed_observations_discarded")
            return 0
        require(False)
    except Exception:
        # In particular, never echo urllib errors containing signed URLs/tokens,
        # subprocess stderr, user paths, native model errors, or report data.
        print("qualification_failed_closed", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
