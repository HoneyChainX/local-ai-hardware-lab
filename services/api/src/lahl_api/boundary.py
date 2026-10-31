"""Local-only HTTP boundaries; no user payloads are logged."""

import json
import os
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

MAX_REQUEST_BYTES = 256 * 1024
DEFAULT_ORIGINS = (
    "http://127.0.0.1:3000,http://localhost:3000,http://127.0.0.1:8000,http://localhost:8000"
)


def reject_constant(_value):
    raise ValueError("non-finite JSON number")


class LocalBoundary:
    def __init__(self, app):
        self.app = app
        self.origins = set(os.environ.get("LAHL_UI_ORIGINS", DEFAULT_ORIGINS).split(","))
        for origin in self.origins:
            parsed = urlsplit(origin)
            if (
                parsed.scheme not in {"http", "https"}
                or parsed.hostname not in {"localhost", "127.0.0.1"}
                or parsed.path
                or parsed.query
                or parsed.fragment
                or parsed.username
                or parsed.password
            ):
                raise ValueError("LAHL_UI_ORIGINS must contain explicit local origins")

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return

        async def reject(status, detail):
            await JSONResponse({"detail": detail}, status_code=status)(scope, receive, send)

        headers = Headers(scope=scope)
        origin = headers.get("origin")
        if (
            origin is not None
            and origin not in self.origins
            or headers.get("sec-fetch-site") == "cross-site"
        ):
            await reject(403, "Cross-site requests are not allowed by this local API.")
            return
        if headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
            await reject(415, "Content-Type must be application/json.")
            return
        try:
            if int(headers.get("content-length", "0")) > MAX_REQUEST_BYTES:
                await reject(413, "Request exceeds the 256 KiB limit.")
                return
        except ValueError:
            await reject(400, "Invalid Content-Length.")
            return
        chunks = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > MAX_REQUEST_BYTES:
                await reject(413, "Request exceeds the 256 KiB limit.")
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        try:
            parsed = json.loads(body, parse_constant=reject_constant)
            pending = [(parsed, 0)]
            while pending:
                value, depth = pending.pop()
                if depth > 64:
                    raise ValueError("JSON nesting exceeds 64 levels")
                children = (
                    value.values()
                    if isinstance(value, dict)
                    else value
                    if isinstance(value, list)
                    else ()
                )
                pending.extend((child, depth + 1) for child in children)
        except (ValueError, UnicodeError, RecursionError):
            await reject(422, "Malformed or non-finite JSON.")
            return

        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send)
