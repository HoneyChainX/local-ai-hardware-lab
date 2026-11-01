"""Explicit artifact acquisition OUTSIDE the Benchmark Agent, before execution."""

import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

from .github import NoRedirect, read_url
from .policy import plan, require
from .resources import quiet


def public_response(url, opener=None):
    opener = opener or urllib.request.build_opener(NoRedirect())
    for _ in range(6):
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname or ""
        require(
            parsed.scheme == "https"
            and parsed.port in (None, 443)
            and not parsed.username
            and not parsed.password
            and not parsed.fragment
        )
        require(not any(ord(c) < 32 for c in url))
        require(host == "huggingface.co" or host.endswith((".huggingface.co", ".hf.co")))
        try:
            return opener.open(urllib.request.Request(url), timeout=20)
        except urllib.error.HTTPError as exc:
            require(exc.code in (301, 302, 303, 307, 308))
            url = urllib.parse.urljoin(url, exc.headers["Location"])
    require(False)


def public_bytes(url, limit):
    with public_response(url) as response:
        body = response.read(limit + 1)
        require(len(body) <= limit)
        return body


def model_metadata(metadata, license_bytes, readme, pointer):
    p = plan()["model"]
    require(
        metadata["sha"] == p["revision"]
        and metadata["private"] is False
        and metadata["gated"] is False
    )
    require(metadata.get("cardData", {}).get("license") == "apache-2.0")
    files = [item for item in metadata["siblings"] if item["rfilename"] == p["filename"]]
    require(len(files) == 1)
    require(files[0]["size"] == p["bytes"] and files[0]["lfs"]["size"] == p["bytes"])
    require(files[0]["lfs"]["sha256"] == p["sha256"])
    require(hashlib.sha256(license_bytes).hexdigest() == p["license_sha256"])
    require(hashlib.sha256(readme).hexdigest() == p["readme_sha256"])
    expected = (
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{p['sha256']}\nsize {p['bytes']}\n"
    ).encode()
    require(pointer == expected)


def download_model(url, target, *, opener=None):
    p = plan()["model"]
    deadline = time.monotonic() + 180
    response = public_response(url, opener)
    temporary = target.with_suffix(".part")
    try:
        count, digest = 0, hashlib.sha256()
        with response, open(temporary, "xb") as output:
            os.chmod(temporary, 0o600)
            while True:
                require(time.monotonic() < deadline)
                chunk = response.read(min(1_048_576, p["bytes"] - count + 1))
                if not chunk:
                    break
                count += len(chunk)
                require(count <= p["bytes"])
                digest.update(chunk)
                output.write(chunk)
        require(count == p["bytes"] and digest.hexdigest() == p["sha256"])
        with open(temporary, "rb") as handle:
            require(handle.read(4) == b"GGUF")
        require(not target.exists())
        temporary.rename(target)
    finally:
        temporary.unlink(missing_ok=True)


def git_output(source, *args):
    value = subprocess.run(
        ["/usr/bin/git", "-C", str(source), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=20,
        check=True,
    ).stdout
    require(len(value) <= 4096)
    return value.decode().strip()


def acquire(data):
    p = plan()
    m = p["model"]
    base = "https://huggingface.co/" + m["repository"]
    metadata = json.loads(
        read_url(
            "https://huggingface.co/api/models/"
            + m["repository"]
            + "/revision/"
            + m["revision"]
            + "?blobs=true"
        )
    )
    license_bytes = public_bytes(base + "/resolve/" + m["revision"] + "/LICENSE", 32768)
    readme = public_bytes(base + "/resolve/" + m["revision"] + "/README.md", 32768)
    pointer = public_bytes(base + "/raw/" + m["revision"] + "/" + m["filename"], 1024)
    model_metadata(metadata, license_bytes, readme, pointer)
    (data / "model-LICENSE").write_bytes(license_bytes)
    download_model(
        base + "/resolve/" + m["revision"] + "/" + m["filename"] + "?download=true",
        data / m["filename"],
    )
    source = data / "upstream"
    require(not source.exists())
    quiet(["/usr/bin/git", "init", str(source)])
    quiet(
        [
            "/usr/bin/git",
            "-C",
            str(source),
            "remote",
            "add",
            "origin",
            "https://github.com/ggml-org/llama.cpp.git",
        ]
    )
    env = {
        "PATH": os.defpath,
        "LANG": "C",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_LFS_SKIP_SMUDGE": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
    }
    quiet(
        [
            "/usr/bin/git",
            "-C",
            str(source),
            "-c",
            "core.hooksPath=/dev/null",
            "fetch",
            "--no-tags",
            "--depth=1",
            "origin",
            p["llama_commit"],
        ],
        timeout=60,
        env=env,
    )
    quiet(
        [
            "/usr/bin/git",
            "-C",
            str(source),
            "-c",
            "core.hooksPath=/dev/null",
            "checkout",
            "--detach",
            "FETCH_HEAD",
        ],
        env=env,
    )
    require(git_output(source, "rev-parse", "HEAD") == p["llama_commit"])
    require(git_output(source, "status", "--porcelain", "--untracked-files=no") == "")


def file_sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(1_048_576):
            digest.update(chunk)
    return digest.hexdigest()


def build(data):
    p = plan()
    source, output = data / "upstream", data / "build"
    require(git_output(source, "rev-parse", "HEAD") == p["llama_commit"])
    cmake = shutil.which("cmake", path="/usr/local/bin:/usr/bin:/bin")
    require(cmake is not None)
    quiet([cmake, "-S", str(source), "-B", str(output), *p["cmake_flags"]], timeout=90)
    quiet(
        [cmake, "--build", str(output), "--target", "llama-server", "--parallel", "2"],
        timeout=540,
    )
    cache = (output / "CMakeCache.txt").read_text()
    for option in p["cmake_flags"]:
        name, value = option[2:].split("=", 1)
        require(f"{name}:BOOL={value}" in cache or f"{name}:STRING={value}" in cache)
    require(git_output(source, "status", "--porcelain", "--untracked-files=no") == "")
    binary = output / "bin/llama-server"
    with open(binary, "rb") as handle:
        require(handle.read(4) == b"\x7fELF")
    return {
        "llama_commit": p["llama_commit"],
        "binary_sha256": file_sha(binary),
        "model_sha256": file_sha(data / p["model"]["filename"]),
    }
