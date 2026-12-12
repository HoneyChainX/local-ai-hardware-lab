"use client";

import { useState } from "react";
import { formatRange, type Configuration, type ModelArtifact, type Workload } from "@/lib/api";
import { createPassport, type Passport } from "@/lib/passport";

type Row = { index: number; passport: Passport | null };

export function CapabilityMap({ model, workload, computers }: {
  model: ModelArtifact;
  workload: Workload;
  computers: Configuration[];
}) {
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<{ key: string; rows: Row[] } | null>(null);
  const key = JSON.stringify({ model, workload, computers });
  async function run() {
    if (pending || computers.length < 1 || computers.length > 10) return;
    setPending(true); setResult(null);
    const rows: Row[] = [];
    try {
      for (const [index, configuration] of computers.entries()) {
        try {
          rows.push({ index, passport: await createPassport({ model, workload, configuration }) });
        } catch {
          rows.push({ index, passport: null });
        }
      }
      setResult({ key, rows });
    } finally { setPending(false); }
  }
  return (
    <section className="developer-panel" aria-label="Hardware capability map">
      <div className="section-title"><h2>Hardware capability map</h2></div>
      <p className="notice">Compare your declared computers against one exact artifact and workload.
        No benchmark, universal ranking, detection or server persistence.</p>
      <div className="card">
        <p>{computers.length} configured computers · {workload.context_tokens} context tokens</p>
        <button type="button" className="primary" disabled={pending} onClick={() => void run()}>
          Map current hardware capabilities
        </button>
        {pending && <p role="status">Assessing declared configurations…</p>}
        {result && result.key !== key && <p role="status">Inputs changed. Generate the map again.</p>}
        {result && result.key === key && (
          <div className="literacy-grid">
            {result.rows.map(({ index, passport }) => (
              <div key={index}>
                <h3>{index + 1}. {computers[index].hardware.label}</h3>
                {passport ? (
                  <>
                    <p>Readiness: {passport.readiness}</p>
                    <p>Compatibility: {passport.compatibility_status}</p>
                    <p>RAM required: {formatRange(passport.ram.required_bytes)}</p>
                    <p>GPU required: {passport.gpu.used ? formatRange(passport.gpu.required_bytes) : "Not used"}</p>
                    <p>Hardware: {passport.hardware_origin} · Experimental</p>
                  </>
                ) : <p>Assessment unavailable — no result confirmed.</p>}
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
