"""Bounded direct IPv4 loopback HTTP/SSE. No DNS, proxy, redirects, cookies, or retry."""

import json
import math
import socket
import time

from .linux import owned_listener
from .process import RuntimeFailure

MAX_BODY = 1_048_576
MAX_STREAM = 8_388_608
MAX_FRAME = 65_536


def _pairs(items):
    result = {}
    for name, value in items:
        if name in result:
            raise ValueError("duplicate_runtime_key")
        result[name] = value
    return result


def parse_json(body):
    def reject(_):
        raise ValueError("nonfinite_runtime_json")

    def depth(value, level=0):
        if level > 24:
            raise ValueError("runtime_json_too_deep")
        if isinstance(value, dict):
            for item in value.values():
                depth(item, level + 1)
        elif isinstance(value, list):
            for item in value:
                depth(item, level + 1)
        elif type(value) is float and not math.isfinite(value):
            raise ValueError("nonfinite_runtime_json")

    try:
        if len(body) > MAX_BODY:
            raise ValueError("runtime_json_too_large")
        data = json.loads(body, parse_constant=reject, object_pairs_hook=_pairs)
        depth(data)
        if not isinstance(data, dict):
            raise ValueError("invalid_runtime_json")
        return data
    except (ValueError, TypeError, RecursionError):
        raise RuntimeFailure("protocol_mismatch") from None


class Response:
    def __init__(self, guardian, control, key, method, path, data=None):
        if (method, path) not in {
            ("GET", "/health"),
            ("GET", "/props"),
            ("POST", "/tokenize"),
            ("POST", "/completion"),
        }:
            raise RuntimeFailure("protocol_mismatch")
        guardian.checkpoint(control)
        if not owned_listener(guardian.owned.pid, guardian.owned.creation_identity, guardian.port):
            raise ConnectionRefusedError("owned_listener_not_ready")
        self.guardian, self.control = guardian, control
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.settimeout(0.1)
        self.buffer = b""
        self.total = 0
        try:
            self.socket.connect(("127.0.0.1", guardian.port))
            payload = (
                b""
                if data is None
                else json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
            )
            request = (
                f"{method} {path} HTTP/1.1\r\nHost: 127.0.0.1:{guardian.port}\r\n"
                f"Authorization: Bearer {key}\r\nConnection: close\r\n"
                f"Content-Type: application/json\r\nContent-Length: {len(payload)}\r\n\r\n"
            ).encode()
            self.sent_ns = time.perf_counter_ns()
            self.socket.sendall(request + payload)
            while b"\r\n\r\n" not in self.buffer:
                self.buffer += self._recv()
                if len(self.buffer) > 16_384:
                    raise RuntimeFailure("protocol_mismatch")
            raw, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
            lines = raw.decode("ascii").split("\r\n")
            parts = lines[0].split(" ", 2)
            if parts[0] not in {"HTTP/1.0", "HTTP/1.1"} or len(parts) < 2:
                raise RuntimeFailure("protocol_mismatch")
            self.status = int(parts[1])
            self.headers = {}
            for line in lines[1:]:
                name, value = line.split(":", 1)
                name = name.lower()
                if name in self.headers or name.strip() != name:
                    raise RuntimeFailure("protocol_mismatch")
                self.headers[name] = value.strip()
            if "transfer-encoding" in self.headers and "content-length" in self.headers:
                raise RuntimeFailure("protocol_mismatch")
        except BaseException:
            self.socket.close()
            raise

    def _recv(self):
        while True:
            self.guardian.checkpoint(self.control)
            try:
                chunk = self.socket.recv(8192)
            except TimeoutError:
                continue
            if not chunk:
                self.guardian.checkpoint(self.control)
                raise RuntimeFailure("protocol_mismatch")
            self.total += len(chunk)
            if self.total > MAX_STREAM:
                raise RuntimeFailure("protocol_mismatch")
            return chunk

    def _take(self, count):
        while len(self.buffer) < count:
            self.buffer += self._recv()
        result, self.buffer = self.buffer[:count], self.buffer[count:]
        return result

    def chunks(self):
        if self.headers.get("transfer-encoding", "").lower() == "chunked":
            while True:
                while b"\r\n" not in self.buffer:
                    self.buffer += self._recv()
                    if b"\r\n" not in self.buffer and len(self.buffer) > 64:
                        raise RuntimeFailure("protocol_mismatch")
                line, self.buffer = self.buffer.split(b"\r\n", 1)
                if len(line) > 64 or b";" in line:
                    raise RuntimeFailure("protocol_mismatch")
                count = int(line, 16)
                if count < 0 or count > MAX_BODY:
                    raise RuntimeFailure("protocol_mismatch")
                if count == 0:
                    if self._take(2) != b"\r\n":
                        raise RuntimeFailure("protocol_mismatch")
                    return
                remaining = count
                while remaining:
                    if not self.buffer:
                        self.buffer = self._recv()
                    size = min(remaining, len(self.buffer))
                    chunk, self.buffer = self.buffer[:size], self.buffer[size:]
                    remaining -= size
                    yield chunk
                if self._take(2) != b"\r\n":
                    raise RuntimeFailure("protocol_mismatch")
        elif "content-length" in self.headers:
            remaining = int(self.headers["content-length"])
            if not 0 <= remaining <= MAX_STREAM:
                raise RuntimeFailure("protocol_mismatch")
            while remaining:
                if not self.buffer:
                    self.buffer = self._recv()
                count = min(len(self.buffer), remaining)
                chunk, self.buffer = self.buffer[:count], self.buffer[count:]
                yield chunk
                remaining -= count
        else:
            raise RuntimeFailure("protocol_mismatch")

    def json(self):
        body = bytearray()
        for chunk in self.chunks():
            body.extend(chunk)
            if len(body) > MAX_BODY:
                raise RuntimeFailure("protocol_mismatch")
        return parse_json(body)

    def close(self):
        self.buffer = b""
        self.socket.close()


class SSE:
    """Bound frames before JSON parsing; raw content/tokens discarded by caller."""

    def __init__(self):
        self.buffer = b""

    def feed(self, chunk):
        self.buffer += chunk
        frames = []
        while True:
            ends = [(self.buffer.find(mark), mark) for mark in (b"\n\n", b"\r\n\r\n")]
            ends = [(position, mark) for position, mark in ends if position >= 0]
            if not ends:
                break
            position, mark = min(ends)
            raw, self.buffer = self.buffer[:position], self.buffer[position + len(mark) :]
            if len(raw) > MAX_FRAME:
                raise RuntimeFailure("protocol_mismatch")
            lines = raw.replace(b"\r\n", b"\n").split(b"\n")
            data = b"\n".join(line[5:].lstrip(b" ") for line in lines if line.startswith(b"data:"))
            if data and data != b"[DONE]":
                frames.append(parse_json(data))
        if len(self.buffer) > MAX_FRAME:
            raise RuntimeFailure("protocol_mismatch")
        return frames

    def finish(self):
        if self.buffer.strip():
            raise RuntimeFailure("protocol_mismatch")
