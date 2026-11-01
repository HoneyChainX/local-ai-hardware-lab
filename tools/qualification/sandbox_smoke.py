"""Synthetic PR/CI resource-control test. NEVER imports/runs a benchmark adapter/model."""

import os
import socket
import subprocess
import sys
from pathlib import Path

from . import resources
from .policy import ROOT, require
from .worker import environment_checks


def probe(root):
    environment_checks()
    require(os.getuid() != 0)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
    try:
        (root / "data/read-only-canary").write_text("must fail")
    except OSError:
        pass
    else:
        require(False)
    # Synthetic handoff only: exercise the SAME bounded reader against regular,
    # symlink, hardlink, FIFO, over-size and wrong-permission worker files. No
    # schema/agent imports or realistic performance values enter this CI probe.
    sample = root / "data/work/sanitized-summary.json"
    sample.write_bytes(b"TEST_ONLY_HANDOFF_NOT_BENCHMARK_EVIDENCE")
    sample.chmod(0o600)

    def read(path):
        return subprocess.run(
            [sys.executable, "-I", "-c", resources.SUMMARY_READER, str(path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )

    require(read(sample).returncode == 0)
    link = sample.with_name("symlink")
    link.symlink_to(sample)
    require(read(link).returncode != 0)
    link.unlink()
    os.link(sample, link)
    require(read(sample).returncode != 0)
    link.unlink()
    os.mkfifo(link, mode=0o600)
    require(read(link).returncode != 0)
    link.unlink()
    sample.chmod(0o644)
    require(read(sample).returncode != 0)
    sample.chmod(0o600)
    sample.write_bytes(b"X" * 65537)
    require(read(sample).returncode != 0)
    sample.write_bytes(b"TEST_ONLY_HANDOFF_NOT_BENCHMARK_EVIDENCE")
    (root / "data/work/smoke-status").write_bytes(b"sandbox_checks_passed\n")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "probe":
        probe(Path(sys.argv[2]))
        return
    root = resources.prepare_space(os.environ)
    try:
        (root / "data/read-only-canary").write_text("synthetic test only")
        (root / "data/read-only-canary").chmod(0o666)  # Test the read-only mount, not UID denial.
        resources.work_owner(root)
        command = [sys.executable, "-m", "tools.qualification.sandbox_smoke", "probe", str(root)]
        resources.quiet(
            resources.systemd_command(
                os.environ, "smoke", command, directory=ROOT, writable=root / "data/work"
            ),
            timeout=45,
        )
        resources.verify_status(root / "data/work/smoke-status", b"sandbox_checks_passed\n")
        require(resources.read_worker_summary(root) == b"TEST_ONLY_HANDOFF_NOT_BENCHMARK_EVIDENCE")
        print("synthetic_sandbox_checks_passed_no_benchmark")
    finally:
        resources.cleanup(os.environ)


if __name__ == "__main__":
    main()
