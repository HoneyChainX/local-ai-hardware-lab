"""Private adapter-side guardian IPC. Never expose argv, paths, PIDs, or errors."""

import json
import os
import select
import subprocess
import sys
from threading import Event, Lock, Thread

from .linux import process_state
from .private import PrivateRunSpec
from .providers import Control, OwnedRuntime


class RuntimeFailure(Exception):
    def __init__(self, reason="runtime_failed", *, runtime=None):
        self.reason = reason
        self.runtime = runtime
        super().__init__(reason)


def safe_parent_environment():
    # Never silently inherit fit/device/model/loader/preload overrides into a run.
    prefixes = ("LLAMA_", "GGML_", "CUDA_", "HIP_", "ROCR_", "VK_", "LD_", "DYLD_")
    if any(name.startswith(prefixes) for name in os.environ):
        raise RuntimeFailure("unsafe_environment")
    return {"PATH": os.defpath, "LANG": "C", "LC_ALL": "C"}


class Guardian:
    def __init__(self, spec: PrivateRunSpec, session: Control, session_key: str):
        self.spec, self.session = spec, session
        self.owned = None
        self.port = None
        self._buffer = b""
        self._lock = Lock()
        self._closed = Event()
        self._bridge = None
        self._process = None
        if sys.platform != "linux" or not hasattr(os, "O_NOFOLLOW"):
            raise RuntimeFailure("unsupported_platform")
        if (
            spec.adapter != "llama_cpp_v080_cpu"
            or spec.settings.backend != "cpu"
            or spec.device_locator
        ):
            raise RuntimeFailure("unsupported_backend")
        if spec.executable_identity is None or spec.model_identity is None:
            raise RuntimeFailure("plan_changed")
        # Recheck before creating even the worker. Guardian rechecks opened FDs again.
        from .private import FileIdentity

        for path, expected in (
            (spec.executable, spec.executable_identity),
            (spec.model, spec.model_identity),
        ):
            try:
                actual = FileIdentity.of(os.lstat(path))
            except OSError:
                raise RuntimeFailure("plan_changed") from None
            if actual != expected:
                raise RuntimeFailure("plan_changed")
        initial = session.bounded(spec.limits.startup_seconds)
        config = {
            "executable": spec.executable,
            "model": spec.model,
            "executable_identity": [
                getattr(spec.executable_identity, n) for n in spec.executable_identity.__slots__
            ],
            "model_identity": [
                getattr(spec.model_identity, n) for n in spec.model_identity.__slots__
            ],
            "settings": spec.settings.model_dump(mode="json"),
            "session_key": session_key,
            "session_deadline_ns": session.deadline_ns,
            "deadline_ns": initial.deadline_ns,
            "shutdown_ns": int(spec.limits.shutdown_seconds * 1e9),
            "reap_ns": int(spec.limits.reap_seconds * 1e9),
        }
        self._process = subprocess.Popen(
            [sys.executable, "-I", "-m", "lahl_benchmark.guardian"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=safe_parent_environment(),
            start_new_session=True,
            bufsize=0,
            close_fds=True,
        )
        try:
            self._process.stdin.write(json.dumps(config).encode() + b"\n")
            os.set_blocking(self._process.stdout.fileno(), False)
            message = self._read_message(initial)
            if message.get("event") != "started":
                reason = message.get("reason")
                raise RuntimeFailure(
                    reason if reason in {"plan_changed", "protocol_mismatch"} else "runtime_failed"
                )
            self.owned = OwnedRuntime(
                message["pid"], message["identity"], launched_ns=message["launched_ns"]
            )
            if type(message["port"]) is not int or not 1 <= message["port"] <= 65535:
                raise RuntimeFailure()
            self.port = message["port"]
            self._bridge = Thread(target=self._watch_cancellation, daemon=True)
            self._bridge.start()
        except BaseException:
            self.close()
            raise

    def _read_message(self, control):
        while b"\n" not in self._buffer:
            control.checkpoint()
            ready, _, _ = select.select([self._process.stdout], [], [], 0.02)
            if not ready:
                continue
            chunk = os.read(self._process.stdout.fileno(), 4096)
            if not chunk:
                raise RuntimeFailure("runtime_exited")
            self._buffer += chunk
            if len(self._buffer) > 8192:
                raise RuntimeFailure()
        line, self._buffer = self._buffer.split(b"\n", 1)
        return json.loads(line)

    def command(self, command, **fields):
        with self._lock:
            if self._process is not None and self._process.stdin is not None:
                try:
                    self._process.stdin.write(
                        json.dumps({"command": command, **fields}).encode() + b"\n"
                    )
                except (BrokenPipeError, ValueError):
                    pass  # A hard deadline/parent teardown may already have closed it.

    def phase(self, control: Control):
        control.checkpoint()
        self.command("phase", deadline_ns=control.deadline_ns)

    def _watch_cancellation(self):
        while not self._closed.wait(0.02):
            if self.session.cancelled.is_set():
                self.command("cancel")
                return

    def checkpoint(self, control: Control):
        control.checkpoint()
        try:
            state, identity, _ = process_state(self.owned.pid)
            if identity != self.owned.creation_identity or state == "Z":
                # Prefer the actual deadline/cancellation over a generic exit.
                control.checkpoint()
                raise RuntimeFailure("runtime_exited")
        except FileNotFoundError:
            control.checkpoint()
            raise RuntimeFailure("runtime_exited") from None

    def close(self):
        if self._process is None:
            return
        self._closed.set()
        self.command("close")
        self._process.stdin.close()  # EOF also guarantees fail-closed cleanup.
        if self._bridge is not None:
            self._bridge.join(timeout=0.1)
        try:
            self._process.wait(
                timeout=self.spec.limits.shutdown_seconds + self.spec.limits.reap_seconds
            )
        except subprocess.TimeoutExpired:
            # The worker should only reach this under an OS-level failure. Do not
            # kill unrelated processes or pretend cleanup succeeded.
            raise RuntimeFailure("runtime_failed") from None
        finally:
            self._process.stdout.close()
            self._process = None
