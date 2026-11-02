"""Bounded scratch storage and Linux cgroup/network sandbox command construction."""

import os
import shutil
import subprocess
from pathlib import Path

from .policy import plan, require


def quiet(argv, *, timeout=60, cwd=None, env=None):
    result = subprocess.run(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=timeout,
        check=False,
        cwd=cwd,
        env=env,
    )
    require(result.returncode == 0)


def scratch(environ):
    base = Path(environ["RUNNER_TEMP"])
    require(base.is_absolute())
    return base / "lahl-m2-qualification"


def prepare_space(environ):
    root = scratch(environ)
    image = root.with_suffix(".img")
    require(not root.exists() and not image.exists())
    require(shutil.disk_usage(root.parent).free >= plan()["limits"]["disk_bytes"] + 2 * 2**30)
    with open(image, "xb") as handle:
        handle.truncate(plan()["limits"]["disk_bytes"])
    root.mkdir(mode=0o700)
    quiet(["/usr/bin/sudo", "-n", "/usr/sbin/mkfs.ext4", "-q", "-m", "0", str(image)])
    quiet(
        ["/usr/bin/sudo", "-n", "/usr/bin/mount", "-o", "loop,nodev,nosuid", str(image), str(root)]
    )
    quiet(["/usr/bin/sudo", "-n", "/usr/bin/chmod", "0755", str(root)])
    quiet(["/usr/bin/sudo", "-n", "/usr/bin/mkdir", str(root / "data")])
    quiet(
        [
            "/usr/bin/sudo",
            "-n",
            "/usr/bin/chown",
            f"{os.getuid()}:{os.getgid()}",
            str(root / "data"),
        ]
    )
    (root / "data" / "work").mkdir(mode=0o700)
    (root / "data" / "tmp").mkdir(mode=0o700)
    return root


def unit_name(environ, stage):
    from .policy import run_id

    require(stage in {"acquire", "build", "run", "smoke"})
    return "lahl-m2-" + run_id(environ["GITHUB_RUN_ID"]) + "-" + stage


def systemd_command(environ, stage, command, *, directory, writable):
    limits = plan()["limits"]
    require(stage in {"acquire", "build", "run", "smoke"})
    memory = limits["build_memory_bytes"] if stage == "build" else limits["run_memory_bytes"]
    seconds = {
        "acquire": limits["acquire_seconds"],
        "build": limits["build_seconds"],
        "run": limits["run_seconds"],
        "smoke": 30,
    }[stage]
    properties = {
        "MemoryMax": str(memory),
        "MemorySwapMax": "0",
        "OOMPolicy": "kill",
        "CPUQuota": "200%" if stage == "build" else "100%",
        "TasksMax": "256" if stage == "build" else "128",
        "RuntimeMaxSec": str(seconds),
        "TimeoutStopSec": "10",
        "KillMode": "control-group",
        "SendSIGKILL": "yes",
        "NoNewPrivileges": "yes",
        "ProtectSystem": "strict",
        "ProtectHome": "read-only",
        "ProtectControlGroups": "yes",
        "ProtectProc": "invisible",
        "ProtectKernelTunables": "yes",
        "PrivateDevices": "yes",
        "TemporaryFileSystem": "/tmp:rw,size=64M,mode=1777 /var/tmp:rw,size=16M,mode=1777",
        "LimitCORE": "0",
        "PrivateNetwork": "no" if stage == "acquire" else "yes",
        "RestrictSUIDSGID": "yes",
        "CapabilityBoundingSet": "",
        "UMask": "0077",
        "StandardOutput": "null",
        "StandardError": "null",
        "ReadWritePaths": str(writable),
    }
    if stage in {"run", "smoke"}:
        from .policy import ROOT

        source = str(scratch(environ))
        require(" " not in source and " " not in str(ROOT))
        # Traverse through public namespace aliases, not a private runner home.
        # The installed agent is non-editable, so it has no home-directory .pth paths.
        properties["BindReadOnlyPaths"] = f"{ROOT}:/opt/lahl-code {source}:/opt/lahl-qualification"
        properties["ReadWritePaths"] = "/opt/lahl-qualification/data/work"
        directory = "/opt/lahl-code"
        command = [str(item).replace(source, "/opt/lahl-qualification") for item in command]
    argv = [
        "/usr/bin/sudo",
        "-n",
        "/usr/bin/systemd-run",
        "--quiet",
        "--wait",
        "--collect",
        "--service-type=exec",
        "--unit=" + unit_name(environ, stage),
        "--uid=" + ("65534" if stage in {"run", "smoke"} else str(os.getuid())),
        "--gid=" + ("65534" if stage in {"run", "smoke"} else str(os.getgid())),
        "--working-directory=" + str(directory),
    ]
    argv.extend("--property=" + name + "=" + value for name, value in properties.items())
    temporary = str(scratch(environ) / "data/tmp") if stage in {"acquire", "build"} else "/tmp"
    return [
        *argv,
        "/usr/bin/env",
        "-i",
        "PATH=/usr/local/bin:/usr/bin:/bin",
        "LANG=C",
        "LC_ALL=C",
        "TMPDIR=" + temporary,
        *command,
    ]


def work_owner(root):
    quiet(["/usr/bin/sudo", "-n", "/usr/bin/chown", "65534:65534", str(root / "data/work")])


def verify_status(path, expected):
    result = subprocess.run(
        ["/usr/bin/sudo", "-n", "/usr/bin/head", "-c", "65", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    require(result.returncode == 0 and result.stdout == expected)


# A fixed bounded reader, not a shell or privileged parser. The worker UID cannot
# make sudo follow symlinks, read a device/FIFO, or return more than 64 KiB + 1.
SUMMARY_READER = """
import os, stat, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
with os.fdopen(fd, 'rb') as handle:
    info = os.fstat(handle.fileno())
    assert stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
    assert info.st_uid == 65534 and info.st_nlink == 1 and info.st_size <= 65536
    body = handle.read(65537)
    assert len(body) <= 65536
    sys.stdout.buffer.write(body)
"""


def read_worker_summary(root):
    result = subprocess.run(
        [
            "/usr/bin/sudo",
            "-n",
            "/usr/bin/python3",
            "-I",
            "-c",
            SUMMARY_READER,
            str(root / "data/work/sanitized-summary.json"),
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=5,
        check=False,
        env={"PATH": "/usr/bin:/bin", "LANG": "C"},
    )
    require(result.returncode == 0 and len(result.stdout) <= 65536)
    return result.stdout


def cleanup(environ):
    # Never inspect journal/stdout logs or export anything during teardown.
    for stage in ("acquire", "build", "run", "smoke"):
        subprocess.run(
            ["/usr/bin/sudo", "-n", "/usr/bin/systemctl", "stop", unit_name(environ, stage)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
    root = scratch(environ)
    if os.path.ismount(root):
        quiet(["/usr/bin/sudo", "-n", "/usr/bin/umount", str(root)], timeout=30)
    if root.exists():
        root.rmdir()
    root.with_suffix(".img").unlink(missing_ok=True)
