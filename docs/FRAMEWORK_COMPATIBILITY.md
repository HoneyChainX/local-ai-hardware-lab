# Local inference framework compatibility matrix

**Research snapshot:** 2026-11-01  
**Scope:** local text-generation inference on consumer NVIDIA GPUs. This is a source-based compatibility review, not a benchmark report or a declaration that LAHL supports these frameworks.

## Evidence labels

- **Documented upstream** means the framework's current primary documentation describes the capability or requirement.
- **LAHL implemented** means code exists in this repository for that runtime/profile.
- **LAHL qualified** means real hardware and model runs have passed the project's qualification protocol. No GPU framework is qualified by this document.
- **Estimate** means analytical guidance, not a measured result. No tokens/s figures are estimated here.

Upstream compatibility can change. Recheck the linked framework documentation and pin the runtime version, model artifact, and GPU stack for any implementation or comparison.

## Compatibility matrix

| Framework | Model / quantization path | NVIDIA compatibility documented upstream | Memory and placement | Performance use case | LAHL status |
| --- | --- | --- | --- | --- | --- |
| **llama.cpp** | GGUF; upstream lists integer weight quantization from 1.5-bit through 8-bit. CUDA backend; CPU+GPU hybrid inference is supported. | CUDA targets NVIDIA GPUs. Exact model architecture, CUDA build, GPU generation, and kernels still matter. | Can offload part of a model to GPU and leave other weights on CPU. KV cache, compute buffers, and runtime allocations are additional to artifact weight bytes. | Good first reference for a local single-user CUDA profile. `llama-bench` separates prompt processing (`pp`) and generation (`tg`) and supports repeated runs and structured output. | **Implemented:** pinned v0.8.0 CPU adapter only. **GPU:** not implemented or qualified. The estimator's documented operational rule is Linux x86-64 + Llama GGUF and must not be read as GPU qualification. |
| **Ollama** | Packaged model artifacts with runtime-managed loading; GPU and KV-cache settings are documented. Check the chosen model's actual quantization and artifact digest. | Current GPU docs list NVIDIA compute capability 5.0+; driver minimum is generally 550+, with 5.0–6.2 requiring 570+. | Chooses a fitting GPU when possible and spreads a model across GPUs if it does not fit on one. Parallel requests increase reserved context/KV memory. KV cache supports f16, q8_0, and q4_0 when configured as documented. | Convenient local chat/API runner. Record actual parallelism and context; convenience defaults are not a fixed benchmark protocol. | **Not implemented or qualified.** A useful follow-up runtime profile, especially for consumer desktop usability. |
| **vLLM** | Hugging Face ecosystem formats and multiple quantization backends, including GPTQ, AWQ, INT8, FP8, and GGUF; support depends on model, method, and GPU. | Current CUDA install docs list compute capability 7.5+ and Linux. Native Windows is unsupported; WSL is a documented option. | Paged KV-cache management and batching target serving workloads. Memory depends on weights, KV cache, batch/concurrency, and reserved runtime space; do not infer a fixed VRAM minimum from model size alone. | Strong candidate for concurrent serving and aggregate throughput. Its serving throughput is not directly comparable to single-request decode speed from a desktop runner. | **Not implemented or qualified.** Candidate for a distinct Linux/CUDA serving profile, not a substitute for the existing CPU adapter. |
| **ExLlamaV2** | GPTQ and EXL2-oriented CUDA inference; EXL2 conversion targets a selected average bits-per-weight. Artifact format is a compatibility constraint. | Upstream describes it as a library for modern consumer-class GPUs. Check current project maintenance, supported architectures, and model support before adopting. | Lower-bit EXL2 artifacts can reduce weight storage; model-specific kernels and KV cache still require additional device memory. No generic fit guarantee. | Candidate for fast single-user generation on consumer GPUs; needs same-device measurement before claiming a speed advantage. | **Not implemented or qualified.** Optional comparison candidate after a pinned artifact/runtime recipe exists. |
| **Transformers + bitsandbytes** | Hugging Face model ecosystem; bitsandbytes supports 4-bit NF4/FP4 and 8-bit paths. It can load supported floating-point checkpoints with a quantization configuration. | Current docs list NF4/FP4 on Pascal or newer and LLM.int8 on Turing or newer; OS/CUDA/backend requirements also apply. | Weight quantization reduces stored/loaded weight memory, while activations, KV cache, framework buffers, and CUDA allocations remain. | Useful for broad model experimentation and custom Python pipelines. Do not assume this general-purpose loading path is a tuned serving engine. | **Not implemented or qualified.** Potential reference for HF-format compatibility, with explicit dependency/version pins. |
| **TensorRT-LLM** | NVIDIA deployment path with quantization methods including INT8, FP8, and weight-only 4-bit options; supported methods vary by model and GPU. Engines/configuration add model-specific build artifacts. | Consult its supported hardware and per-model quantization matrices. Do not assume every TensorRT-LLM optimization applies to GeForce cards. | Engine workspace, KV cache, and build-time artifacts matter in addition to weights. Record engine-build memory and inference memory separately. | Candidate for NVIDIA-optimized deployment after setup/build costs are included in the comparison. | **Not implemented or qualified.** Later-stage candidate; higher implementation and maintenance cost. |
| **TensorRT for RTX** | NVIDIA RTX inference runtime intended for consumer/workstation RTX applications; this is distinct from TensorRT-LLM. | Current prerequisites document RTX Turing (CC 7.5) and newer, including RTX 20/30/40/50 families. | Runtime and generated engine allocations remain model/application-specific. | Relevant if LAHL later evaluates an application-integrated RTX path; not a drop-in substitute for a generic local model server. | **Not implemented or qualified.** Keep distinct from TensorRT-LLM in any future adapter. |

### Shortlisting guidance

1. **llama.cpp CUDA:** first GPU measurement target because LAHL already has a pinned llama.cpp adapter and a transparent local benchmark tool. This still requires a new CUDA profile and real qualification.
2. **Ollama:** usability and model-packaging compatibility target; pin the resolved model artifact and all memory-affecting settings.
3. **vLLM:** serving-throughput target with its own Linux/CUDA profile and request-load protocol.
4. **ExLlamaV2, Transformers/bitsandbytes, and TensorRT:** optional comparison targets when the product question or model artifact calls for them.

These are implementation priorities, not speed rankings.

## Memory model: confirmed principles vs estimates

### Confirmed principles

- Use the exact model artifact byte size where available. Quantization labels alone do not specify a universal artifact size.
- Total runtime memory is more than weights: KV cache, compute/workspace buffers, runtime reservation, and headroom also matter.
- KV-cache memory depends on attention/model dimensions, cache precision, context length, and number of concurrent sequences. Runtime layouts and allocation policies can differ.
- CPU offload may permit a model to execute when its weights exceed VRAM, but it does not imply a particular layer mapping or speed.
- A theoretical memory fit is not runtime compatibility or evidence of acceptable performance.

These principles match the current [LAHL estimator documentation](../README.md#what-the-estimate-means) and the [MVP specification](MVP_SPEC.md).

### Weight-only sizing estimate

A rough lower-bound estimate is:

`weight bytes ≈ parameter count × quantization bits ÷ 8`

| Nominal parameters | 4-bit weights | 8-bit weights | FP16 weights |
| ---: | ---: | ---: | ---: |
| 7B | ~3.5 GB | ~7 GB | ~14 GB |
| 14B | ~7 GB | ~14 GB | ~28 GB |

**These are estimates, not measured artifact sizes or VRAM requirements.** Quantization metadata, embeddings/output tensors, alignment, mixed-precision layers, and runtime-specific packing change the real footprint. These figures exclude KV cache, buffers, CUDA context, and other processes.

For standard full attention, LAHL's documented baseline is:

`KV bytes = 2 × layers × context tokens × KV heads × head dimension × bytes per KV element × concurrent requests`

Backend allocation can differ from this analytical baseline. Do not use a weight-only estimate as a pass/fail capacity result.

## Throughput and reproducibility

There is no defensible framework-wide tokens/s ranking in this source review. Throughput depends on model and quantization, GPU and power/thermal state, software build and kernels, prompt length, generated length, context depth, batch size, concurrency, offload placement, and cache/warm-up state.

The primary benchmark tools also measure different things:

- **llama.cpp `llama-bench`:** prompt-processing and generation tests, repeated measurements, average and standard deviation, and CSV/JSON/JSONL output. Its documentation says tokenization and sampling time are excluded.
- **vLLM benchmarks:** throughput and serving tools that can simulate request rate/concurrency. vLLM documents that default results are not guaranteed reproducible and that online request scheduling is difficult to make deterministic.
- **Ollama and application-level tests:** useful for end-to-end user experience, but must record model resolution, server settings, context, and request pattern.
- **TensorRT:** record engine build configuration and build time separately from steady-state inference.

For cross-framework results, pin and publish at least:

1. GPU model, usable VRAM, driver, OS, CUDA/runtime versions, and power/thermal conditions.
2. Framework version/commit, build flags, and selected backend/device.
3. Exact model revision, artifact SHA-256, format, quantization, and any engine-conversion recipe.
4. Context length, input/output token counts, KV precision, batch/microbatch, concurrent requests, and placement/offload settings.
5. Warm-up policy, cache state, number of trials, per-trial values, and memory sampling method/interval.
6. Separate prompt-processing rate, decode rate, time-to-first-token, end-to-end latency, and peak-memory observations. Never collapse them into one “speed” number.

The existing LAHL M2 profile is **CPU-only** and uses a fixed llama.cpp v0.8.0 protocol. It records measured observations only for executed local trials; test doubles are not benchmarks. GPU providers and real GPU qualification remain future work. See [M2 profile and limitations](BENCHMARK_AGENT_M2.md).

## Primary sources

All sources below are upstream project documentation or the LAHL repository itself. Framework documentation is rolling unless an exact version/commit is specified.

- [LAHL README and estimator limits](../README.md)
- [LAHL MVP scientific specification](MVP_SPEC.md)
- [LAHL M2 benchmark profile](BENCHMARK_AGENT_M2.md)
- [llama.cpp README: backends, quantization, CPU/GPU inference](https://github.com/ggml-org/llama.cpp/blob/master/README.md)
- [llama.cpp build guide: CUDA](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md#cuda)
- [llama.cpp `llama-bench` protocol](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md)
- [Ollama NVIDIA GPU support and driver requirements](https://github.com/ollama/ollama/blob/main/docs/gpu.mdx)
- [Ollama FAQ: concurrency, memory, KV cache](https://github.com/ollama/ollama/blob/main/docs/faq.mdx)
- [vLLM NVIDIA CUDA installation and requirements](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/index.html?device=cuda)
- [vLLM quantization support matrix](https://docs.vllm.ai/en/stable/features/quantization/)
- [vLLM reproducibility limits](https://docs.vllm.ai/en/latest/usage/reproducibility/)
- [vLLM serving benchmark](https://docs.vllm.ai/en/latest/api/vllm/benchmarks/serve/)
- [ExLlamaV2 upstream repository](https://github.com/turboderp-org/exllamav2)
- [ExLlamaV2 EXL2 conversion method](https://github.com/turboderp-org/exllamav2/blob/master/doc/convert.md)
- [Hugging Face bitsandbytes quantization and hardware compatibility](https://huggingface.co/docs/transformers/quantization/bitsandbytes)
- [NVIDIA TensorRT-LLM quantization](https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/features/quantization.md)
- [NVIDIA TensorRT-LLM supported hardware](https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/supported-hardware.md)
- [NVIDIA TensorRT for RTX prerequisites](https://docs.nvidia.com/deeplearning/tensorrt-rtx/latest/installing-tensorrt-rtx/prerequisites.html)
