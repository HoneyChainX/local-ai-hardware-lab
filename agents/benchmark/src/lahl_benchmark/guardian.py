"""Internal Linux guardian. Only the consent-gated adapter starts this agent worker.

The runtime is a new session/group. Keep its leader unreaped until AFTER group
cleanup, preventing PID/PGID reuse when signalling. Pipe EOF (even parent SIGKILL)
and monotonic hard deadlines kill the group independently of parent Python I/O.
This is resource supervision, not a sandbox for malicious trusted executables.
"""

import json
import os
import select
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time

from .linux import process_state
from .private import FileIdentity


def _send(**message):
    os.write(1, json.dumps(message, separators=(",", ":")).encode() + b"\n")


def _identity(status):
    item = FileIdentity.of(status)
    return [getattr(item, name) for name in item.__slots__]


def _open_selected(path, expected, *, model=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        status = os.fstat(fd)
        if not stat.S_ISREG(status.st_mode) or _identity(status) != expected:
            raise ValueError("plan_changed")
        if model and os.pread(fd, 4, 0) != b"GGUF":
            raise ValueError("protocol_mismatch")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _kill_group(child):
    # Never poll()/wait() before this: a zombie leader anchors the process-group ID.
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _run(config):
    binary = model = None
    child = None
    try:
        binary = _open_selected(config["executable"], config["executable_identity"])
        model = _open_selected(config["model"], config["model_identity"], model=True)
        # A reservation reduces collisions; verify actual listener ownership before
        # any authenticated client connection. A foreign listener is never reused.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        s = config["settings"]
        argv = [
            config["executable"],
            "--model",
            f"/proc/self/fd/{model}",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--alias",
            "local-benchmark",
            "--ctx-size",
            str(s["context_tokens"]),
            "--batch-size",
            str(s["batch_tokens"]),
            "--ubatch-size",
            str(s["microbatch_tokens"]),
            "--parallel",
            "1",
            "--device",
            "none",
            "--threads",
            "1",
            "--threads-batch",
            "1",
            "--cache-type-k",
            "f16",
            "--cache-type-v",
            "f16",
            "--gpu-layers",
            "0",
            "--no-kv-offload",
            "--fit",
            "off",
            "--no-warmup",
            "--no-context-shift",
            "--cache-ram",
            "0",
            "--spec-type",
            "none",
            "--no-webui",
            "--no-slots",
            "--sleep-idle-seconds",
            "-1",
        ]
        with tempfile.TemporaryDirectory(prefix="lahl-runtime-") as directory:
            launched_ns = time.perf_counter_ns()
            child = subprocess.Popen(
                argv,
                executable=f"/proc/self/fd/{binary}",
                pass_fds=(binary, model),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=directory,
                env={
                    "PATH": os.defpath,
                    "LANG": "C",
                    "LC_ALL": "C",
                    "LLAMA_API_KEY": config["session_key"],
                },
                start_new_session=True,
                close_fds=True,
            )
            _, identity, _ = process_state(child.pid)
            _send(
                event="started",
                pid=child.pid,
                identity=identity,
                port=port,
                launched_ns=launched_ns,
            )
            session_deadline = config["session_deadline_ns"]
            deadline = min(config["deadline_ns"], session_deadline)
            buffer = b""
            os.set_blocking(0, False)
            while True:
                if time.perf_counter_ns() >= deadline:
                    _kill_group(child)
                    _send(event="stopped", reason="deadline_exceeded")
                    break
                ready, _, _ = select.select(
                    [0], [], [], min(0.02, max(0, (deadline - time.perf_counter_ns()) / 1e9))
                )
                if not ready:
                    continue
                chunk = os.read(0, 4096)
                if not chunk:
                    _kill_group(child)  # Parent died/closed control pipe.
                    break
                buffer += chunk
                if len(buffer) > 4096:
                    raise ValueError("invalid_control")
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    message = json.loads(line)
                    if message.get("command") == "phase":
                        candidate = message["deadline_ns"]
                        if type(candidate) is not int:
                            raise ValueError("invalid_control")
                        deadline = min(candidate, session_deadline)
                    elif message.get("command") in {"cancel", "close"}:
                        if message["command"] == "close":
                            try:
                                os.killpg(child.pid, signal.SIGTERM)
                            except ProcessLookupError:
                                pass
                            until = min(
                                time.perf_counter_ns() + config["shutdown_ns"], session_deadline
                            )
                            while time.perf_counter_ns() < until:
                                if process_state(child.pid)[0] == "Z":
                                    break
                                time.sleep(0.01)
                        _kill_group(child)
                        _send(
                            event="stopped",
                            reason="cancelled" if message["command"] == "cancel" else "closed",
                        )
                        return
                    else:
                        raise ValueError("invalid_control")
    finally:
        if child is not None:
            _kill_group(child)
            child.wait(timeout=config["reap_ns"] / 1e9)
        for fd in (binary, model):
            if fd is not None:
                os.close(fd)


def main():
    try:
        # This private worker owns its wait policy; inherited SIGCHLD=SIG_IGN
        # must not auto-reap the leader and invalidate the PGID lifetime anchor.
        signal.signal(signal.SIGCHLD, signal.SIG_DFL)
        # Do not wait indefinitely for configuration from a dead/stalled parent.
        ready, _, _ = select.select([0], [], [], 5)
        if not ready:
            return 2
        raw = sys.stdin.buffer.readline(32_769)
        if len(raw) > 32_768 or not raw.endswith(b"\n"):
            return 2
        config = json.loads(raw)
        if (
            type(config["session_deadline_ns"]) is not int
            or time.perf_counter_ns() >= config["session_deadline_ns"]
        ):
            return 2
        _run(config)
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        try:
            code = str(exc) if isinstance(exc, ValueError) else "runtime_failed"
            _send(
                event="error",
                reason=code if code in {"plan_changed", "protocol_mismatch"} else "runtime_failed",
            )
        except OSError:
            pass
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
