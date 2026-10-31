"""TEST-ONLY llama.cpp wire double. All timings/counters are SIMULATED, not benchmarks.

Invoked only by explicitly configured tests. No raw content is exported or seeded.
"""

import json
import os
import signal
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Do not let stdlib HTTPServer resolve its local display name.
socket.getfqdn = lambda *args: "localhost"
model = sys.argv[sys.argv.index("--model") + 1]
with open(model, "rb") as handle:
    assert handle.read(4) == b"GGUF"
    config = json.loads(handle.read())
mode = config.get("mode", "ok")
if config.get("audit"):
    with open(config["audit"], "a") as handle:
        handle.write(f"{os.getpid()}\n")
assert os.environ["LLAMA_API_KEY"]
assert not any(name.startswith(("LD_", "CUDA_", "HF_")) for name in os.environ)
if mode in {"ignore_term", "children"}:
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
if mode == "children":
    child = os.fork()
    if child == 0:
        if config.get("audit"):
            with open(config["audit"], "a") as handle:
                handle.write(f"{os.getpid()}\n")
        while True:
            time.sleep(1)
if mode == "startup_hang":
    while True:
        time.sleep(1)
if mode == "crash":
    raise SystemExit(7)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def authorized(self):
        return self.headers.get("Authorization") == "Bearer " + os.environ["LLAMA_API_KEY"]

    def reply(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.authorized():
            return self.reply({}, 401)
        if self.path == "/health":
            return self.reply(
                {"status": "loading model" if mode == "unready" else "ok"},
                503 if mode == "unready" else 200,
            )
        if self.path == "/props":
            return self.reply(
                {
                    "build_info": "b1-" + ("deadbee" if mode == "wrong_version" else "8642541"),
                    "default_generation_settings": {
                        "n_ctx": 2048 if mode == "context_mismatch" else 4096
                    },
                    "total_slots": 1,
                    "model_path": "/private/SECRET-MODEL.gguf",
                    "chat_template": "PRIVATE PROMPT CANARY",
                    "private_identifier": "GPU-SECRET-ID",
                }
            )
        return self.reply({}, 404)

    def do_POST(self):
        if not self.authorized():
            return self.reply({}, 401)
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            assert body["add_special"] is True
            return self.reply({"tokens": list(range(2048))})
        assert self.path == "/completion"
        assert len(body["prompt"]) == 512 and body["cache_prompt"] is False
        assert body["return_tokens"] and body["ignore_eos"] and body["seed"] == 0
        if mode in {"request_hang", "children"}:
            while True:
                time.sleep(1)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

        def event(data):
            wire = b"data: " + json.dumps(data).encode() + b"\n\n"
            # Split across both HTTP chunks and TCP writes.
            for offset in range(0, len(wire), 41):
                chunk = wire[offset : offset + 41]
                self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                self.wfile.flush()

        event({"stop": False, "prompt_progress": {"processed": 1}, "tokens": []})
        for index in range(128):
            event(
                {
                    "stop": False,
                    "content": "PRIVATE COMPLETION CANARY",
                    "tokens": [] if mode == "no_tokens" else [index],
                }
            )
            if mode == "dribble":
                time.sleep(0.05)
        if mode == "interrupted":
            self.close_connection = True
            return
        event(
            {
                "stop": True,
                "content": "PRIVATE COMPLETION CANARY",
                "prompt": "PRIVATE PROMPT CANARY",
                "tokens": [],
                "tokens_evaluated": 512,
                "tokens_predicted": 128,
                "tokens_cached": 639,
                "stop_type": "eos" if mode == "early_eos" else "limit",
                "truncated": False,
                "generation_settings": {
                    "n_predict": 128,
                    "seed": 0,
                    "temperature": 0,
                    "ignore_eos": True,
                    "speculative.types": "none",
                    "samplers": ["temperature"],
                    "stop": [],
                },
                "timings": {
                    "cache_n": 1 if mode == "cached" else 0,
                    "prompt_n": 512,
                    "prompt_ms": 100,
                    "prompt_per_second": 5120,
                    "predicted_n": 128,
                    "predicted_ms": 1000,
                    "predicted_per_second": 127,
                },
            }
        )
        self.wfile.write(b"0\r\n\r\n")
        self.wfile.flush()


server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), Handler)
server.serve_forever()
