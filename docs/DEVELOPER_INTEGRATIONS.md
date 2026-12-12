# Developer integrations (unreleased)

All operations are explicitly invoked through the Python SDK. These modules do not change the default offline CLI, inference runtime, or local HTTP API.

## Hugging Face

```python
from lahl_simulation.integrations import fetch_hf_llama_config

# Supply a real public namespace/model and full 40-character revision.
# model = fetch_hf_llama_config(repo_id, revision, allow_network=True)
```

Only config.json is fetched, over HTTPS from huggingface.co. No credentials, implicit proxy, model weights, remote code, or model execution. Same-origin resolve-cache redirects are permitted; cross-origin redirects are refused. Response size is capped at 256 KiB, and the socket timeout is five seconds (not an overall deadline). Gated models, authentication, license review, and independent artifact identity verification are not supported. Returned geometry is metadata, not proof of compatibility. See [Hub file documentation](https://huggingface.co/docs/huggingface_hub/en/package_reference/file_download).

## Existing local runtime endpoints

```python
from lahl_simulation.integrations import probe_llama_cpp, probe_ollama

# Explicitly invoke only for a server you intend to inspect:
# probe_ollama(port=11434, consent=True)
# probe_llama_cpp(port=8080, consent=True)
```

Ollama uses GET /api/version; llama.cpp uses GET /health. Requests target 127.0.0.1 only, do not follow redirects, and do not start a runtime or inspect model names. A reported health status is not proof of identity or version. There is no performance or runtime compatibility expansion. See [Ollama version](https://docs.ollama.com/api/version) and [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

## Local hardware discovery

```python
from lahl_simulation.discovery import discover_hardware

# discovery = discover_hardware(consent=True)
```

Returns a coarse OS label, normalized CPU architecture and OS-reported total physical RAM where available. Linux and macOS use sysconf when supported; Windows uses GlobalMemoryStatusEx. Containers or virtual machines may expose host totals or limited views. Missing RAM, GPU and usable capacities stay unknown. No serial, hostname, process enumeration, external network or upload. Do not automatically substitute total RAM for usable capacity. Real cross-platform qualification is pending.

## Verification

Unit tests use mocked metadata and OS responses. No live network request, actual local runtime, or cross-platform hardware qualification is established by these tests. The benchmark agent's separate scientific and privacy gates remain unchanged.

## Optional Linux graphics discovery

```sh
python -m lahl_simulation discover --consent --graphics
```

Without --graphics, no graphics provider runs. The Linux provider inspects DRM
card entries and returns coarse vendor categories (NVIDIA, AMD, Intel, other).
If the AMD kernel driver exposes mem_info_vram_total, that reported total is
included; it is not usable VRAM or a claim about dedicated memory. NVIDIA/Intel
totals, model names, driver versions and Windows/macOS graphics providers are not
implemented. A missing entry is not evidence of no GPU. No device IDs, paths,
serials or hostnames are returned, no external executable is invoked, and no
results are uploaded. At most 16 entries are returned. This is mock-tested,
not qualified against actual hardware. Hardware discovery remains explicitly local
and is not exposed as an HTTP or MCP operation.

## Model Explorer

The local web panel accepts caller-supplied Llama config.json and a full revision SHA, previews mapped geometry, and applies it only when requested. The stateless POST /api/developer/v1/models/import route performs no external fetch. CLI equivalents: `python -m lahl_simulation import-model metadata.json` (repo_id, revision, config) and `python -m lahl_simulation hf-config namespace/model FULL_COMMIT_SHA --allow-network` (explicit HTTPS metadata retrieval). No weights, credentials, license verification or executable code are fetched. Remote retrieval remains unqualified; the local import path has automated tests.
