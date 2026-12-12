"use client";

import { useState } from "react";
import { z } from "zod";
import type { ModelArtifact } from "@/lib/api";

const count = z.number().int().min(1).max(1000000).nullable();
const imported = z.object({
  label: z.string().min(1).max(200),
  revision: z.string().regex(/^[0-9a-f]{40}$/),
  architecture: z.literal("llama"),
  format: z.null(),
  quantization: z.null(),
  artifact_bytes: z.null(),
  layers: count, attention_heads: count, kv_heads: count, head_dim: count,
  attention_variant: z.null(), kv_dtype: z.null(),
  parameter_count: z.null(), active_parameters: z.null(),
  provenance: z.object({ origin: z.literal("user_supplied"), description: z.string() }),
});

export function ModelExplorer({ onApply, disabled }: {
  onApply: (model: ModelArtifact) => void;
  disabled: boolean;
}) {
  const [repo, setRepo] = useState("");
  const [revision, setRevision] = useState("");
  const [config, setConfig] = useState("");
  const [pending, setPending] = useState(false);
  const [preview, setPreview] = useState<ModelArtifact | null>(null);
  const [error, setError] = useState(false);
  function clear() { setPreview(null); setError(false); }

  async function inspect() {
    if (pending || disabled) return;
    clear(); setPending(true);
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    try {
      const body = JSON.stringify({ repo_id: repo.trim(), revision: revision.trim(), config: JSON.parse(config) });
      if (new TextEncoder().encode(body).length > 256 * 1024) throw new Error("Too large");
      const response = await fetch("/api/developer/v1/models/import", {
        method: "POST", headers: { "Content-Type": "application/json" }, body, signal: controller.signal,
      });
      if (!response.ok) throw new Error("Import rejected");
      const value = imported.parse(await response.json());
      if (value.label !== repo.trim() || value.revision !== revision.trim()) throw new Error("Mismatch");
      setPreview(value);
    } catch { setError(true); }
    finally { clearTimeout(timer); setPending(false); }
  }
  return (
    <section className="developer-panel" aria-label="Model Explorer">
      <div className="section-title"><h2>Model Explorer</h2></div>
      <p className="notice">Inspect real, user-supplied Llama config metadata before applying it.
        The browser does not access Hugging Face or download models. Artifact identity,
        format, size, KV dtype, license and execution remain unverified.</p>
      <div className="card">
        <form onSubmit={(event) => { event.preventDefault(); void inspect(); }}>
          <fieldset disabled={pending || disabled} className="form-body">
            <label>Model repository ID
              <input required maxLength={200} placeholder="namespace/model" value={repo}
                onChange={(event) => { setRepo(event.target.value); clear(); }} />
            </label>
            <label>Exact model commit SHA
              <input required pattern="[0-9a-f]{40}" maxLength={40} value={revision}
                onChange={(event) => { setRevision(event.target.value); clear(); }} />
            </label>
            <label className="developer-json-label">Model config.json
              <textarea required rows={5} maxLength={262144} value={config}
                onChange={(event) => { setConfig(event.target.value); clear(); }} />
            </label>
            <button type="submit" className="primary">Inspect metadata</button>
          </fieldset>
        </form>
        {pending && <p role="status">Inspecting model metadata…</p>}
        {error && <p role="alert">Metadata not confirmed. Check the Llama configuration and full commit SHA.</p>}
        {preview && <div className="developer-result">
          <p>Layers: {preview.layers ?? "Unknown"} · KV heads: {preview.kv_heads ?? "Unknown"} · Head dimension: {preview.head_dim ?? "Unknown"}</p>
          <details><summary>Inspect imported metadata</summary><pre>{JSON.stringify(preview, null, 2)}</pre></details>
          <button type="button" disabled={disabled} onClick={() => onApply(preview)}>
            Replace current model inputs
          </button>
          <p className="hint">This explicitly replaces the model editor fields, including unknowns.
            Review the artifact and memory assumptions before estimating.</p>
        </div>}
      </div>
    </section>
  );
}
