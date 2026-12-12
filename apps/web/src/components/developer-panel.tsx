"use client";

import { useState } from "react";
import { formatBytes, type Configuration, type ModelArtifact, type Workload } from "@/lib/api";
import {
  runDeveloper,
  type Assessment,
  type DeveloperMode,
  type DeveloperResult,
} from "@/lib/developer";

const labels: Record<DeveloperMode, string> = {
  compatibility: "Compatibility",
  recommend: "Model screening",
  optimize: "Configuration frontier",
  cost: "Ownership cost",
};

function Evidence({ value }: { value: Assessment }) {
  return (
    <div className="developer-evidence">
      <strong>{value.compatibility.status} · {value.theoretical_fit}</strong>
      <p>Conditional assessment: {value.fit_state}</p>
      <ul>{value.compatibility.reasons.map((reason, i) => <li key={i}>{reason}</li>)}</ul>
      {value.missing_fields.length > 0 && (
        <p>Missing: {value.missing_fields.join(", ")}</p>
      )}
    </div>
  );
}

export function Results({ result }: { result: DeveloperResult }) {
  if (result.mode === "compatibility") return <Evidence value={result.data} />;
  if (result.mode === "recommend") return (
    <div>{result.data.map((row) => (
      <div className="developer-row" key={row.index}>
        <h4>{row.index + 1}. {row.model.label} — {row.disposition}</h4>
        {row.assessment && <Evidence value={row.assessment} />}
      </div>
    ))}</div>
  );
  if (result.mode === "optimize") return (
    <div>{result.data.map((row) => (
      <div className="developer-row" key={row.index}>
        <h4>Candidate {row.index + 1} · Group {row.comparison_group + 1}</h4>
        <p>{row.pareto_candidate ? "Conditional frontier candidate" : "Not on conditional frontier"}</p>
        <p>Context: {row.context_tokens} · GPU: {formatBytes(row.gpu_required_upper)}
          {" · RAM: "}{formatBytes(row.ram_required_upper)} (upper budgets)</p>
        <Evidence value={row.assessment} />
      </div>
    ))}</div>
  );
  const cost = result.data;
  return (
    <div className="developer-evidence">
      <h3>Total: {cost.total_cost} {cost.currency}</h3>
      <p>Purchase: {cost.purchase_price} · Electricity: {cost.energy_cost} {cost.currency}</p>
      <p>Energy: {cost.energy_kwh} kWh · Price date: {cost.price_date}</p>
      <p>Performance per currency: unavailable — no qualified comparable measurements.</p>
    </div>
  );
}

export function DeveloperPanel({
  model, workload, computers,
}: {
  model: ModelArtifact;
  workload: Workload;
  computers: Configuration[];
}) {
  const [mode, setMode] = useState<DeveloperMode>("compatibility");
  const [input, setInput] = useState("");
  const [result, setResult] = useState<DeveloperResult | null>(null);
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);

  function clear() {
    setResult(null);
    setFailed(false);
  }

  function load() {
    const current = { model, workload, configuration: computers[0] };
    const template = mode === "compatibility" ? current :
      mode === "recommend" ? { configuration: computers[0], workload, models: [model] } :
      mode === "optimize" ? { candidates: computers.map((configuration) => ({ model, workload, configuration })) } :
      { purchase_price: "", price_date: "", currency: "", average_watts: "", hours: "", tariff_per_kwh: "" };
    setInput(JSON.stringify(template, null, 2));
    clear();
  }

  async function submit() {
    if (pending) return;
    clear();
    setPending(true);
    try {
      setResult(await runDeveloper(mode, input));
    } catch {
      setFailed(true);
    } finally {
      setPending(false);
    }
  }

  return (
    <section aria-label="Developer decision tools" className="developer-panel">
      <div className="section-title">
        <span className="step">04</span><h2>Developer decision tools</h2>
      </div>
      <p className="notice">These local requests are not saved. Estimates are experimental;
        model quality, speed and real execution are not verified.</p>
      <div className="card">
        <form onSubmit={(event) => { event.preventDefault(); void submit(); }}>
          <fieldset className="form-body" disabled={pending}>
            <label>Decision tool
              <select value={mode} onChange={(event) => {
                setMode(event.target.value as DeveloperMode);
                setInput("");
                clear();
              }}>
                {Object.entries(labels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
            </label>
            <p className="hint">Load a snapshot of the current inputs or a blank cost template.
              Edit the JSON to add candidates or supply explicit assumptions. Changes in the main
              form do not automatically update this snapshot. Different artifacts or machines
              may fall into separate comparison groups.</p>
            <button type="button" onClick={load}>Load decision inputs</button>
            <label className="developer-json-label">Decision request (JSON)
              <textarea value={input} onChange={(event) => { setInput(event.target.value); clear(); }}
                rows={9} required spellCheck={false} />
            </label>
            <button type="submit" className="primary" disabled={pending || !input.trim()}>
              Run decision tool
            </button>
          </fieldset>
        </form>
        {pending && <p role="status">Evaluating supplied inputs…</p>}
        {failed && <p role="alert" className="error">No result confirmed. Check JSON, inputs and the local API.</p>}
        {result && (
          <div aria-label="Decision result" className="developer-result">
            <p className="hint">Not saved · {result.mode === "cost" ? "Caller-supplied scenario" : "Experimental"}</p>
            <Results result={result} />
            <details><summary>Validated response details</summary>
              <pre>{JSON.stringify(result.data, null, 2)}</pre>
            </details>
          </div>
        )}
      </div>
    </section>
  );
}
