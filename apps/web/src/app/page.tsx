"use client";

import { useRef, useState } from "react";
import exampleData from "@catalog/examples.json";
import {
  ComputerEditor,
  ModelEditor,
  WorkloadEditor,
} from "@/components/editors";
import { ComparisonTable, ResultPanel } from "@/components/results";
import { DeveloperPanel } from "@/components/developer-panel";
import { GuidedDecisions } from "@/components/guided-decisions";
import { CapabilityMap } from "@/components/capability-map";
import { ModelExplorer } from "@/components/model-explorer";
import { HardwarePassportPanel } from "@/components/hardware-passport";
import { LiteracyGuide } from "@/components/literacy-guide";
import {
  runEstimate,
  type Configuration,
  type PredictionResponse,
  type SimulationRequest,
} from "@/lib/api";

const examples = exampleData as unknown as {
  label: string;
  request: SimulationRequest;
}[];

export default function Home() {
  const [model, setModel] = useState(examples[0].request.model);
  const [workload, setWorkload] = useState(examples[0].request.workload);
  const [computers, setComputers] = useState<Configuration[]>(
    examples.slice(0, 2).map((example) => example.request.configuration),
  );
  const [epoch, setEpoch] = useState(0);
  const [computerIds, setComputerIds] = useState([0, 1]);
  const nextComputerId = useRef(2);
  const [predictions, setPredictions] = useState<PredictionResponse[]>([]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  function changed() {
    setDirty(true);
    setError(null);
  }
  function loadExample(index: number) {
    const example = structuredClone(examples[index].request);
    setModel(example.model);
    setWorkload(example.workload);
    setComputers([
      example.configuration,
      structuredClone(
        examples[(index + 1) % examples.length].request.configuration,
      ),
    ]);
    setPredictions([]);
    setComputerIds([nextComputerId.current++, nextComputerId.current++]);
    setError(null);
    setDirty(false);
    setEpoch((value) => value + 1);
  }
  async function run(mode: "simulate" | "compare") {
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      const results = await runEstimate(
        mode,
        mode === "simulate"
          ? { model, workload, configuration: computers[0] }
          : { model, workload, configurations: computers },
      );
      setPredictions(results);
      setDirty(false);
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "The request failed. Please try again.",
      );
    } finally {
      setPending(false);
    }
  }
  function validate(form: HTMLFormElement, mode: "simulate" | "compare") {
    const controls = form.querySelectorAll<
      HTMLInputElement | HTMLSelectElement
    >("input, select");
    for (const control of controls) {
      const computer = control.closest<HTMLElement>("[data-computer-index]");
      if (
        mode === "simulate" &&
        computer &&
        computer.dataset.computerIndex !== "1"
      )
        continue;
      if (!control.reportValidity()) return false;
    }
    return true;
  }
  return (
    <>
      <header className="masthead">
        <a className="wordmark" href="/">
          RunAtlas <span>AI</span>
        </a>
        <span className="version">MVP 0.1 · Experimental</span>
      </header>
      <main>
        <section className="hero">
          <p className="eyebrow">AI Hardware Literacy</p>
          <h1>
            Know your machine.
            <br />
            Know your AI.
          </h1>
          <p className="lede">
            Predict before you buy. Understand before you run. Explore how your
            hardware, model and workload interact through transparent memory
            budgets and conditional compatibility assessments.
          </p>
          <div className="principles">
            <span>Separate GPU &amp; RAM budgets</span>
            <span>Explicit uncertainty</span>
            <span>Telemetry off</span>
          </div>
        </section>
        <aside className="notice intro">
          <strong>Start with an example, keep its limits in view.</strong> All
          starter profiles and overhead ranges are synthetic. Estimates are
          analytical, with no verified benchmarks, throughput predictions, or
          accuracy claims. Requests are saved to your configured PostgreSQL
          database.
        </aside>
        <LiteracyGuide />
        <section className="examples" aria-label="Synthetic examples">
          <span>Load a synthetic example</span>
          <div>
            {examples.map((example, index) => (
              <button
                type="button"
                key={example.label}
                disabled={pending}
                onClick={() => loadExample(index)}
              >
                {example.label}
              </button>
            ))}
          </div>
        </section>
        <ModelExplorer disabled={pending} onApply={(value) => { setModel(value); changed(); }} />
        <form
          noValidate
          onSubmit={(event) => {
            event.preventDefault();
            if (validate(event.currentTarget, "simulate")) void run("simulate");
          }}
        >
          <fieldset disabled={pending} className="form-body">
            <div className="section-title">
              <span className="step">01</span>
              <h2>Define one workload</h2>
              <p>One artifact. One workload. A fair comparison.</p>
            </div>
            <div className="shared-grid">
              <ModelEditor
                value={model}
                onChange={(value) => {
                  setModel(value);
                  changed();
                }}
              />
              <WorkloadEditor
                value={workload}
                onChange={(value) => {
                  setWorkload(value);
                  changed();
                }}
              />
            </div>
            <div className="section-title">
              <span className="step">02</span>
              <h2>Configure your computers</h2>
              <p>Capacity, placement, and memory assumptions.</p>
            </div>
            <div className="computer-grid">
              {computers.map((computer, index) => (
                <ComputerEditor
                  key={`${epoch}-${computerIds[index]}`}
                  number={index + 1}
                  value={computer}
                  onChange={(value) => {
                    setComputers((previous) =>
                      previous.map((entry, i) => (i === index ? value : entry)),
                    );
                    changed();
                  }}
                  onRemove={
                    computers.length > 2
                      ? () => {
                          setComputers((previous) =>
                            previous.filter((_, i) => i !== index),
                          );
                          setComputerIds((previous) =>
                            previous.filter((_, i) => i !== index),
                          );
                          changed();
                        }
                      : undefined
                  }
                />
              ))}
            </div>
            <button
              className="add"
              type="button"
              disabled={computers.length >= 10}
              onClick={() => {
                const addedId = nextComputerId.current++;
                setComputerIds((previous) => [...previous, addedId]);
                setComputers((previous) => [
                  ...previous,
                  {
                    ...structuredClone(previous[0]),
                    hardware: {
                      ...structuredClone(previous[0].hardware),
                      label: `Computer ${previous.length + 1}`,
                    },
                  },
                ]);
                changed();
              }}
            >
              + Add computer
            </button>
            <div className="actions">
              <button className="primary" type="submit">
                Estimate first computer
              </button>
              <button
                className="secondary"
                type="button"
                onClick={(event) => {
                  const form = event.currentTarget.form;
                  if (form && validate(form, "compare")) void run("compare");
                }}
              >
                Compare computers <span aria-hidden="true">↗</span>
              </button>
              <p>
                Saved to your configured database. No analytics or automatic
                uploads.
              </p>
            </div>
          </fieldset>
        </form>
        <section
          className="results-section"
          aria-label="Estimates"
          aria-busy={pending}
        >
          <div className="section-title">
            <span className="step">03</span>
            <h2>Read the evidence</h2>
          </div>
          {pending && (
            <p role="status" className="notice">
              Calculating memory budgets and saving the result…
            </p>
          )}
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          {dirty && predictions.length > 0 && (
            <p className="notice" role="status">
              Inputs have changed. Run the estimate again to update these
              results.
            </p>
          )}
          {predictions.length === 0 && !pending && (
            <div className="empty-state">
              <span aria-hidden="true">◇</span>
              <p>Your estimate will appear here.</p>
              <p className="hint">
                A memory fit does not establish runtime support or execution
                speed.
              </p>
            </div>
          )}
          {predictions.length > 1 && (
            <ComparisonTable predictions={predictions} />
          )}
          <div className="result-list">
            {predictions.map((prediction) => (
              <ResultPanel
                key={prediction.prediction_id}
                prediction={prediction}
              />
            ))}
          </div>
        </section>
        <HardwarePassportPanel model={model} workload={workload} computers={computers} />
        <CapabilityMap model={model} workload={workload} computers={computers} />
        <GuidedDecisions model={model} workload={workload} computers={computers} />
        <DeveloperPanel model={model} workload={workload} computers={computers} />
      </main>
      <footer>
        <span>RunAtlas AI · AI Hardware Literacy</span>
        <p>
          Experimental analytical estimates. Independent empirical validation is
          still needed.
        </p>
      </footer>
    </>
  );
}
