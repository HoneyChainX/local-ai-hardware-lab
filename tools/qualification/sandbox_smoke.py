"""Synthetic PR/CI resource-control test. NEVER imports/runs a benchmark adapter/model."""

import os
import socket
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
        print("synthetic_sandbox_checks_passed_no_benchmark")
    finally:
        resources.cleanup(os.environ)


if __name__ == "__main__":
    main()
