"use client";

import { useState } from "react";
import { formatBytes, formatRange, type Configuration, type ModelArtifact, type Workload } from "@/lib/api";
import { createPassport, type Passport, type ResourceSummary } from "@/lib/passport";
import { downloadPassport, passportExport } from "@/lib/passport-export";
import { UpgradePlanner } from "./upgrade-planner";

const readiness = {
  conditional_fit: "Conditional memory fit",
  memory_shortfall: "Memory shortfall under assumptions",
  unsupported: "Unsupported configuration",
  needs_evidence: "More evidence needed",
};

function Resource({ name, value }: { name: string; value: ResourceSummary }) {
  return (
    <div className="passport-resource">
      <h3>{name}</h3>
      <p>{value.used ? value.fit : "Not used by this allocation"}</p>
      <dl>
        <dt>Declared capacity</dt><dd>{formatBytes(value.capacity_bytes)}</dd>
        <dt>Required range</dt><dd>{formatRange(value.required_bytes)}</dd>
        <dt>Conditional shortfall range</dt>
        <dd>{!value.used ? "Not applicable" :
          value.shortfall_lower_bytes === null || value.shortfall_upper_bytes === null ? "Unknown" :
            formatRange({ lower: value.shortfall_lower_bytes, upper: value.shortfall_upper_bytes })}</dd>
      </dl>
    </div>
  );
}

export function HardwarePassportPanel({ model, workload, computers }: {
  model: ModelArtifact;
  workload: Workload;
  computers: Configuration[];
}) {
  const [index, setIndex] = useState(0);
  const [result, setResult] = useState<{ key: string; data: Passport } | null>(null);
  const [pending, setPending] = useState(false);
  const [exportError, setExportError] = useState(false);
  const [error, setError] = useState(false);
  const configuration = computers[index];
  const request = { configuration, model, workload };
  const key = JSON.stringify(request);
  async function run() {
    if (!configuration || pending) return;
    setPending(true); setResult(null); setError(false); setExportError(false);
    try {
      setResult({ key, data: await createPassport(request) });
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }
  const current = result?.key === key ? result.data : null;
  return (
    <section className="developer-panel" aria-label="AI Hardware Passport">
      <div className="section-title"><h2>AI Hardware Passport</h2></div>
      <p className="notice">A workload-specific capability summary, not a universal AI score.
        Uses declared inputs only; no hardware scan, benchmark or saved record.</p>
      <div className="card">
        <label>Passport computer
          <select disabled={pending} value={index} onChange={(event) => {
            setIndex(Number(event.target.value)); setResult(null); setError(false);
          }}>
            {computers.map((item, i) => <option key={i} value={i}>{i + 1}. {item.hardware.label}</option>)}
            {!configuration && <option value={index}>Choose an available computer</option>}
          </select>
        </label>
        <p className="hint">Current model: {model.label}. Context: {workload.context_tokens} tokens.</p>
        <button type="button" className="primary" disabled={pending || !configuration} onClick={() => void run()}>
          Generate hardware passport
        </button>
        {pending && <p role="status">Creating workload summary…</p>}
        {error && <p role="alert" className="error">Passport not confirmed. Check declared inputs and local API.</p>}
        {result && !current && <p role="status">Inputs changed. Generate a new passport.</p>}
        {current && (
          <div className="developer-result" aria-label="Hardware passport result">
            <p className="hint">Experimental · Not saved · Execution not verified</p>
            <h3>{readiness[current.readiness]}</h3>
            <p>Hardware: {current.hardware_origin} · Model: {current.model_origin} · Runtime: {current.runtime_origin}</p>
            <p>Compatibility: {current.compatibility_status} · Memory fit: {current.theoretical_fit}</p>
            <div className="literacy-grid">
              <Resource name="System RAM" value={current.ram} />
              <Resource name="GPU memory" value={current.gpu} />
            </div>
            <UpgradePlanner key={key} passport={current} />
            <h4>Review before upgrading</h4>
            <ul>{current.review_steps.map((step, i) => <li key={i}>{step}</li>)}</ul>
            {current.missing_fields.length > 0 && <p>Missing: {current.missing_fields.join(", ")}</p>}
            <details>
              <summary>Preview local export</summary>
              <p className="hint">Review before sharing. Capacity and workload metadata remain
                included. Labels and free-form reasons are omitted. No upload occurs.</p>
              <pre>{JSON.stringify(passportExport(current), null, 2)}</pre>
              <button type="button" onClick={() => {
                setExportError(false);
                try { downloadPassport(current); } catch { setExportError(true); }
              }}>Download passport JSON</button>
              {exportError && <p role="alert">Could not prepare the local download.</p>}
            </details>
            <details><summary>Passport data and compatibility reasons</summary>
              <pre>{JSON.stringify(current, null, 2)}</pre>
            </details>
          </div>
        )}
      </div>
    </section>
  );
}
