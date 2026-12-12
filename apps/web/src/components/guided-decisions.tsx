"use client";

import { useState } from "react";
import exampleData from "@catalog/examples.json";
import { Results } from "./developer-panel";
import type { Configuration, ModelArtifact, SimulationRequest, Workload } from "@/lib/api";
import { runDeveloper, type DeveloperMode, type DeveloperResult } from "@/lib/developer";

const catalog = (exampleData as unknown as { request: SimulationRequest }[])
  .map((entry) => entry.request.model)
  .filter((model, index, all) => all.findIndex((other) =>
    JSON.stringify(other) === JSON.stringify(model)) === index);
const costFields = [
  ["purchase_price", "Purchase price", "number", 1000000000],
  ["price_date", "Price observation date", "date", undefined],
  ["currency", "Currency code", "text", undefined],
  ["average_watts", "Average system power (watts)", "number", 100000],
  ["hours", "Total operating hours", "number", 1000000],
  ["tariff_per_kwh", "Electricity price per kWh", "number", 100000],
] as const;
type CostKey = (typeof costFields)[number][0];
const emptyCost: Record<CostKey, string> = {
  purchase_price: "", price_date: "", currency: "", average_watts: "", hours: "", tariff_per_kwh: "",
};

export function GuidedDecisions({ model, workload, computers }: {
  model: ModelArtifact;
  workload: Workload;
  computers: Configuration[];
}) {
  const [mode, setMode] = useState<DeveloperMode>("compatibility");
  const [computer, setComputer] = useState(0);
  const [includeCurrent, setIncludeCurrent] = useState(true);
  const [examples, setExamples] = useState<number[]>([]);
  const [context, setContext] = useState("");
  const [reviewed, setReviewed] = useState("");
  const [cost, setCost] = useState(emptyCost);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<{ key: string; value: DeveloperResult } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const selected = computers[computer];
  const current = { model, workload, configuration: selected };
  const candidateModels = [...(includeCurrent ? [model] : []), ...examples.map((i) => catalog[i])];
  const contextValue = Number(context);
  const contextValid = context !== "" && Number.isSafeInteger(contextValue) &&
    contextValue >= Math.max(1, workload.input_tokens + workload.output_tokens) &&
    contextValue <= 1000000 && contextValue !== workload.context_tokens;
  const reviewKey = JSON.stringify({ current, context });
  const request = mode === "cost" ? cost :
    mode === "compatibility" ? current :
    mode === "recommend" ? { configuration: selected, workload, models: candidateModels } :
    { candidates: [current, { ...current, workload: { ...workload, context_tokens: contextValue } }] };
  const serialized = JSON.stringify(request);
  const key = JSON.stringify({ mode, serialized });
  const ready = mode === "cost" ? Object.values(cost).every((value) => value.trim() !== "") :
    selected != null && (mode !== "recommend" || candidateModels.length > 0) &&
    (mode !== "optimize" || (contextValid && reviewed === reviewKey));

  function clear() {
    setResult(null);
    setError(null);
  }

  async function submit() {
    if (!ready || pending) return;
    clear();
    setPending(true);
    try {
      const value = await runDeveloper(mode, serialized);
      setResult({ key, value });
    } catch {
      setError("No guided result confirmed. Check the inputs and local API.");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="developer-panel" aria-label="Guided AI decisions">
      <div className="section-title"><h2>Guided AI decisions</h2></div>
      <p className="notice">Explore your hardware without editing JSON. These requests are not
        saved. Results are conditional estimates or caller-supplied cost scenarios, not benchmarks.</p>
      <div className="card">
        <form onSubmit={(event) => { event.preventDefault(); void submit(); }}>
          <fieldset className="form-body" disabled={pending}>
            <label>Guided decision type
              <select value={mode} onChange={(event) => {
                setMode(event.target.value as DeveloperMode); setReviewed(""); clear();
              }}>
                <option value="compatibility">Understand compatibility</option>
                <option value="recommend">Screen models</option>
                <option value="optimize">Compare context options</option>
                <option value="cost">Calculate ownership cost</option>
              </select>
            </label>
            {mode !== "cost" && (
              <>
                <label>Guided computer
                  <select value={computer} onChange={(event) => {
                    setComputer(Number(event.target.value)); setReviewed(""); clear();
                  }}>
                    {computers.map((item, index) => (
                      <option key={index} value={index}>{index + 1}. {item.hardware.label}</option>
                    ))}
                    {!selected && <option value={computer}>Choose an available computer</option>}
                  </select>
                </label>
                <p className="hint">Uses the current main editor inputs, including the declared
                  workload and memory assumptions. These are not automatically detected.</p>
              </>
            )}
            {mode === "recommend" && (
              <div>
                <h4>Choose model artifacts</h4>
                <label className="check"><input type="checkbox" checked={includeCurrent}
                  onChange={(event) => { setIncludeCurrent(event.target.checked); clear(); }} />
                  Current model: {model.label}</label>
                {catalog.map((item, index) => (
                  <label className="check" key={index}><input type="checkbox"
                    checked={examples.includes(index)}
                    onChange={(event) => {
                      setExamples((previous) => event.target.checked
                        ? [...previous, index] : previous.filter((i) => i !== index)); clear();
                    }} />Synthetic teaching example: {item.label}</label>
                ))}
                <p className="hint">Teaching examples are not real model recommendations.
                  Screening compares declared memory fit, not task quality or speed. Review the
                  selected computer's overhead assumptions for every artifact.</p>
              </div>
            )}
            {mode === "optimize" && (
              <>
                <p>Current context: {workload.context_tokens} tokens.</p>
                <label>Alternative context tokens
                  <input type="number" min={Math.max(1, workload.input_tokens + workload.output_tokens)}
                    max={1000000} step={1} required value={context}
                    onChange={(event) => { setContext(event.target.value); setReviewed(""); clear(); }} />
                </label>
                <label className="check"><input type="checkbox"
                  checked={reviewed === reviewKey}
                  onChange={(event) => { setReviewed(event.target.checked ? reviewKey : ""); clear(); }} />
                  I have reviewed the overhead assumptions and want to hold them constant for
                  this hypothetical comparison.</label>
                <p className="hint">Only context changes. This does not establish runtime context
                  limits or overhead scaling. Use the advanced tool for independent assumptions
                  and different placements.</p>
              </>
            )}
            {mode === "cost" && (
              <>
                <div className="fields guided-cost-fields">
                  {costFields.map(([field, label, type, max]) => (
                    <label key={field}>{label}
                      <input type={type} required value={cost[field]}
                        min={type === "number" ? 0 : undefined} max={max}
                        step={type === "number" ? "any" : undefined}
                        pattern={field === "currency" ? "[A-Z]{3}" : undefined}
                        maxLength={field === "currency" ? 3 : undefined}
                        onChange={(event) => {
                          setCost((previous) => ({ ...previous, [field]:
                            field === "currency" ? event.target.value.toUpperCase() : event.target.value }));
                          clear();
                        }} />
                    </label>
                  ))}
                </div>
                <p className="hint">Use average whole-system power, not GPU TDP. Currency is a
                  label only; no tariff, price, exchange rate or power draw is fetched. The result
                  excludes maintenance, financing and resale.</p>
              </>
            )}
            <button className="primary" type="submit" disabled={!ready || pending}>
              Run guided decision
            </button>
          </fieldset>
        </form>
        {pending && <p role="status">Evaluating guided inputs…</p>}
        {error && <p role="alert" className="error">{error}</p>}
        {result && result.key === key && (
          <div className="developer-result" aria-label="Guided decision result">
            <Results result={result.value} />
            <details><summary>Inspect submitted inputs</summary><pre>{JSON.stringify(request, null, 2)}</pre></details>
          </div>
        )}
        {result && result.key !== key && (
          <p role="status" className="notice">Inputs changed. Run the guided decision again.</p>
        )}
      </div>
    </section>
  );
}
