"use client";

import type { Configuration, ModelArtifact, Workload } from "@/lib/api";
import { GiB } from "@/lib/api";
import { NumberField, RangeField, SelectField, TextField } from "./fields";

export function ComputerEditor({
  value,
  onChange,
  number,
  onRemove,
}: {
  value: Configuration;
  onChange: (value: Configuration) => void;
  number: number;
  onRemove?: () => void;
}) {
  const { hardware, runtime, placement, memory = {} } = value;
  function hw(patch: Partial<Configuration["hardware"]>) {
    onChange({ ...value, hardware: { ...hardware, ...patch } });
  }
  return (
    <section
      className="card computer"
      aria-label={`Computer ${number}`}
      data-computer-index={number}
    >
      <div className="card-heading">
        <h3>
          <span className="index">{String(number).padStart(2, "0")}</span>{" "}
          Computer {number}
        </h3>
        {onRemove && (
          <button type="button" className="quiet" onClick={onRemove}>
            Remove computer {number}
          </button>
        )}
      </div>
      <div className="fields">
        <TextField
          label="Computer label"
          value={hardware.label}
          required
          onChange={(label) => hw({ label: label ?? "" })}
        />
        <SelectField
          label="Operating system"
          value={hardware.os ?? ""}
          options={["", "linux", "windows", "macos", "other"]}
          onChange={(os) => hw({ os: os || null })}
        />
        <TextField
          label="CPU description"
          value={hardware.cpu}
          onChange={(cpu) => hw({ cpu })}
        />
        <SelectField
          label="CPU architecture"
          value={hardware.cpu_architecture ?? ""}
          options={["", "x86_64", "arm64", "other"]}
          onChange={(cpu_architecture) =>
            hw({ cpu_architecture: cpu_architecture || null })
          }
        />
        <NumberField
          label="System RAM (GiB)"
          value={hardware.ram_bytes == null ? null : hardware.ram_bytes / GiB}
          step="any"
          onChange={(ram) =>
            hw({ ram_bytes: ram == null ? null : Math.round(ram * GiB) })
          }
        />
        <NumberField
          label="Power limit, if known (watts)"
          min={1}
          step="any"
          value={hardware.power_limit_watts}
          onChange={(power_limit_watts) => hw({ power_limit_watts })}
        />
      </div>
      <label className="check">
        <input
          type="checkbox"
          checked={hardware.gpu != null}
          onChange={(event) =>
            hw({
              gpu: event.target.checked
                ? {
                    vendor: null,
                    architecture: null,
                    memory_kind: "unknown",
                    usable_vram_bytes: null,
                  }
                : null,
            })
          }
        />
        Include a GPU
      </label>
      {hardware.gpu && (
        <div className="fields inset">
          <TextField
            label="GPU vendor"
            value={hardware.gpu.vendor}
            onChange={(vendor) => hw({ gpu: { ...hardware.gpu!, vendor } })}
          />
          <TextField
            label="GPU architecture"
            value={hardware.gpu.architecture}
            onChange={(architecture) =>
              hw({ gpu: { ...hardware.gpu!, architecture } })
            }
          />
          <SelectField
            label="GPU memory type"
            value={hardware.gpu.memory_kind ?? "unknown"}
            options={["unknown", "dedicated", "shared"]}
            onChange={(kind) =>
              hw({
                gpu: {
                  ...hardware.gpu!,
                  memory_kind: kind as "dedicated" | "shared" | "unknown",
                },
              })
            }
          />
          <NumberField
            label="Usable VRAM (GiB)"
            step="any"
            value={
              hardware.gpu.usable_vram_bytes == null
                ? null
                : hardware.gpu.usable_vram_bytes / GiB
            }
            onChange={(size) =>
              hw({
                gpu: {
                  ...hardware.gpu!,
                  usable_vram_bytes:
                    size == null ? null : Math.round(size * GiB),
                },
              })
            }
          />
        </div>
      )}
      <h4>Runtime and placement</h4>
      <div className="fields">
        <TextField
          label="Backend"
          value={runtime.backend}
          onChange={(backend) =>
            onChange({ ...value, runtime: { ...runtime, backend } })
          }
        />
        <TextField
          label="Backend version or commit"
          value={runtime.version}
          onChange={(version) =>
            onChange({ ...value, runtime: { ...runtime, version } })
          }
        />
        <SelectField
          label="Runtime device"
          value={runtime.device}
          options={["cpu", "cuda"]}
          onChange={(device) =>
            onChange({
              ...value,
              runtime: { ...runtime, device: device as "cpu" | "cuda" },
            })
          }
        />
        <SelectField
          label="Runtime provenance"
          value={runtime.provenance?.origin ?? "user_supplied"}
          options={["synthetic", "user_supplied"]}
          onChange={(origin) =>
            onChange({
              ...value,
              runtime: {
                ...runtime,
                provenance: {
                  origin: origin as "synthetic" | "user_supplied",
                  description:
                    origin === "synthetic"
                      ? "Synthetic, unverified runtime profile."
                      : "User-declared, unverified runtime profile.",
                },
              },
            })
          }
        />
        <SelectField
          label="Weight placement"
          value={placement.weights}
          options={["cpu", "gpu", "split"]}
          onChange={(weights) =>
            onChange({
              ...value,
              placement: {
                ...placement,
                weights: weights as "cpu" | "gpu" | "split",
                gpu_weight_bytes: weights === "split" ? null : undefined,
              },
            })
          }
        />
        {placement.weights === "split" && (
          <NumberField
            label="Requested GPU weight bytes"
            required
            value={placement.gpu_weight_bytes}
            onChange={(gpu_weight_bytes) =>
              onChange({
                ...value,
                placement: { ...placement, gpu_weight_bytes },
              })
            }
          />
        )}
        <SelectField
          label="KV cache placement"
          value={placement.kv_cache}
          options={["cpu", "gpu"]}
          onChange={(kv_cache) =>
            onChange({
              ...value,
              placement: { ...placement, kv_cache: kv_cache as "cpu" | "gpu" },
            })
          }
        />
        <SelectField
          label="Hardware provenance"
          value={hardware.provenance?.origin ?? "user_supplied"}
          options={["synthetic", "user_supplied"]}
          onChange={(origin) =>
            hw({
              provenance: {
                origin: origin as "synthetic" | "user_supplied",
                description:
                  origin === "synthetic"
                    ? "Synthetic, unverified example."
                    : "User-declared, unverified hardware.",
              },
            })
          }
        />
      </div>
      <p className="hint">
        Byte splits are hypothetical. Actual tensor and layer placement may
        differ. Power limits are preserved and do not predict speed.
      </p>
      <details className="assumption-editor">
        <summary>Memory assumptions</summary>
        <p className="hint">
          Supply both bounds for each applicable range. These are your
          assumptions, not measured overheads. RAM process buffers must include
          host copies, staging, repacking, and loading peaks. GPU ranges are
          ignored for CPU-only allocation.
        </p>
        <div className="fields">
          {(
            [
              ["gpu_compute", "GPU compute buffers"],
              ["gpu_runtime", "GPU runtime reservation"],
              ["gpu_headroom", "Additional GPU headroom"],
              ["ram_process", "RAM process buffers"],
              ["ram_runtime", "RAM runtime reservation"],
              ["ram_headroom", "System RAM headroom"],
            ] as const
          ).map(([key, label]) => (
            <RangeField
              key={key}
              label={label}
              value={memory[key]}
              onChange={(range) =>
                onChange({ ...value, memory: { ...memory, [key]: range } })
              }
            />
          ))}
        </div>
      </details>
    </section>
  );
}

export function ModelEditor({
  value,
  onChange,
}: {
  value: ModelArtifact;
  onChange: (value: ModelArtifact) => void;
}) {
  function change(patch: Partial<ModelArtifact>) {
    onChange({ ...value, ...patch });
  }
  return (
    <section className="card" aria-label="Shared model artifact">
      <div className="card-heading">
        <h3>Model artifact</h3>
        <span className="tag">Shared across computers</span>
      </div>
      <div className="fields">
        <TextField
          label="Model label"
          required
          value={value.label}
          onChange={(label) => change({ label: label ?? "" })}
        />
        <TextField
          label="Exact model revision"
          value={value.revision}
          onChange={(revision) => change({ revision })}
        />
        <TextField
          label="Model architecture"
          value={value.architecture}
          onChange={(architecture) => change({ architecture })}
        />
        <TextField
          label="Artifact format"
          value={value.format}
          onChange={(format) => change({ format })}
        />
        <TextField
          label="Weight quantization"
          value={value.quantization}
          onChange={(quantization) => change({ quantization })}
        />
        <NumberField
          label="Exact artifact size (bytes)"
          min={1}
          value={value.artifact_bytes}
          onChange={(artifact_bytes) => change({ artifact_bytes })}
        />
        {(
          [
            ["layers", "Layers"],
            ["attention_heads", "Attention heads (optional)"],
            ["kv_heads", "KV heads"],
            ["head_dim", "Head dimension"],
          ] as const
        ).map(([key, label]) => (
          <NumberField
            key={key}
            label={label}
            min={1}
            value={value[key]}
            onChange={(number) => change({ [key]: number })}
          />
        ))}
        <TextField
          label="Attention variant"
          value={value.attention_variant}
          onChange={(attention_variant) => change({ attention_variant })}
        />
        <TextField
          label="KV dtype"
          value={value.kv_dtype}
          onChange={(kv_dtype) => change({ kv_dtype })}
        />
        <SelectField
          label="Model provenance"
          value={value.provenance?.origin ?? "user_supplied"}
          options={["synthetic", "user_supplied"]}
          onChange={(origin) =>
            change({
              provenance: {
                origin: origin as "synthetic" | "user_supplied",
                description:
                  origin === "synthetic"
                    ? "Synthetic, unverified artifact."
                    : "User-declared, unverified artifact metadata.",
              },
            })
          }
        />
      </div>
      <p className="hint">
        Use actual artifact bytes. Parameter count and quantization labels alone
        cannot establish weight memory. Only full attention and unquantized f16,
        bf16, or f32 KV caches are modeled.
      </p>
    </section>
  );
}

export function WorkloadEditor({
  value,
  onChange,
}: {
  value: Workload;
  onChange: (value: Workload) => void;
}) {
  return (
    <section className="card" aria-label="Shared workload">
      <div className="card-heading">
        <h3>Workload</h3>
        <span className="tag">Identical for every comparison</span>
      </div>
      <div className="fields">
        {(
          [
            ["context_tokens", "Context tokens per request"],
            ["batch_tokens", "Batch tokens"],
            ["microbatch_tokens", "Microbatch tokens"],
            ["input_tokens", "Input token count"],
            ["output_tokens", "Output token count"],
            ["concurrent_requests", "Concurrent request slots"],
          ] as const
        ).map(([key, label]) => (
          <NumberField
            key={key}
            label={label}
            required
            value={value[key]}
            min={key === "input_tokens" || key === "output_tokens" ? 0 : 1}
            onChange={(number) => onChange({ ...value, [key]: number ?? 0 })}
          />
        ))}
      </div>
      <p className="hint">
        KV memory reserves the full context for each slot. Batch sizes describe
        processing chunks; they do not multiply KV memory. No concurrency
        performance is predicted.
      </p>
    </section>
  );
}
