import {
  formatBytes,
  formatRange,
  type Estimate,
  type PredictionResponse,
} from "@/lib/api";

const labels = {
  supported: "Supported under assumptions",
  supported_with_offload: "Supported with offload under assumptions",
  unlikely: "Unlikely to fit",
  unknown_unsupported: "Unknown / unsupported",
};

function Budget({ label, budget }: { label: string; budget: Estimate["gpu"] }) {
  return (
    <section className="budget" aria-label={`${label} budget`}>
      <div className="budget-heading">
        <h4>{label}</h4>
        <span>
          {!budget.used && "Not used"}
          {budget.capacity_bytes != null &&
            `${!budget.used ? " · " : ""}${formatBytes(budget.capacity_bytes)} capacity`}
          {budget.used && budget.capacity_bytes == null && "Unknown capacity"}
        </span>
      </div>
      <dl>
        {Object.entries(budget.components).map(([name, range]) => (
          <div key={name}>
            <dt>{name.replaceAll("_", " ")}</dt>
            <dd>{formatRange(range)}</dd>
          </div>
        ))}
        <div className="subtotal">
          <dt>Allocation before headroom</dt>
          <dd>{formatRange(budget.allocation_bytes)}</dd>
        </div>
        <div className="total">
          <dt>Required including headroom</dt>
          <dd>{formatRange(budget.required_bytes)}</dd>
        </div>
        <div>
          <dt>Remaining after headroom</dt>
          <dd>{formatRange(budget.remaining_bytes)}</dd>
        </div>
      </dl>
      <p className="hint">
        Memory fit: <strong>{budget.fit}</strong>
      </p>
    </section>
  );
}

export function ComparisonTable({
  predictions,
}: {
  predictions: PredictionResponse[];
}) {
  return (
    <div className="table-wrap">
      <table>
        <caption>Same model artifact and workload for every computer</caption>
        <thead>
          <tr>
            <th>Computer</th>
            <th>GPU required</th>
            <th>RAM required</th>
            <th>Memory fit</th>
            <th>Runtime compatibility</th>
          </tr>
        </thead>
        <tbody>
          {predictions.map(({ prediction_id, result }) => (
            <tr key={prediction_id}>
              <th scope="row">{result.inputs.configuration.hardware.label}</th>
              <td>{formatRange(result.gpu.required_bytes)}</td>
              <td>{formatRange(result.ram.required_bytes)}</td>
              <td>{result.theoretical_fit}</td>
              <td>{result.compatibility.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ResultPanel({
  prediction,
}: {
  prediction: PredictionResponse;
}) {
  const { result, prediction_id } = prediction;
  const { configuration, model, workload } = result.inputs;
  const synthetic = [
    configuration.hardware.provenance,
    configuration.runtime.provenance,
    model.provenance,
  ].some((provenance) => provenance?.origin === "synthetic");
  return (
    <article
      className="card result"
      aria-label={`Result for ${configuration.hardware.label}`}
    >
      <div className="card-heading">
        <h3>{configuration.hardware.label}</h3>
        <span className="evidence">{result.evidence.level}</span>
      </div>
      <p className={`fit-state ${result.fit_state}`}>
        {labels[result.fit_state]}
      </p>
      <p>{result.evidence.description}</p>
      {synthetic && (
        <p className="notice">
          Synthetic example. This is not a verified hardware or model result.
        </p>
      )}
      <p className="hint">
        {model.label} · revision {model.revision ?? "unknown"} ·{" "}
        {configuration.runtime.backend ?? "unknown backend"}{" "}
        {configuration.runtime.version ?? "unknown version"} ·{" "}
        {workload.context_tokens.toLocaleString()} context tokens per request
      </p>
      <div className="budget-grid">
        <Budget label="GPU" budget={result.gpu} />
        <Budget label="System RAM" budget={result.ram} />
      </div>
      <p>
        KV-cache baseline:{" "}
        <strong>{formatBytes(result.kv_cache_baseline_bytes)}</strong>. Budgeted
        KV allocation:{" "}
        <strong>{formatRange(result.kv_cache_allocation_bytes)}</strong>.
        Theoretical memory fit: <strong>{result.theoretical_fit}</strong>.
      </p>
      <p className="hint">
        Per-slot context upper bound:{" "}
        {result.allocated_context_tokens_per_request ?? "unknown"} tokens.
        Policy: {result.kv_allocation_policy}.
      </p>
      <h4>Runtime compatibility: {result.compatibility.status}</h4>
      <ul>
        {result.compatibility.reasons.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
      {result.warnings.length > 0 && (
        <div className="notice">
          <h4>Uncertainty and limitations</h4>
          <ul>
            {result.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      )}
      {result.missing_fields.length > 0 && (
        <div className="notice">
          <h4>Missing inputs</h4>
          <ul>
            {result.missing_fields.map((field) => (
              <li key={field}>
                {field
                  .replace("configuration.", "")
                  .replaceAll("_", " ")
                  .replaceAll(".", " / ")}
              </li>
            ))}
          </ul>
        </div>
      )}
      <details>
        <summary>Assumptions, provenance, and reproducibility</summary>
        <ul>
          {result.assumptions.map((assumption) => (
            <li key={assumption}>{assumption}</li>
          ))}
        </ul>
        <p>
          Hardware: {configuration.hardware.provenance?.origin} —{" "}
          {configuration.hardware.provenance?.description}
        </p>
        <p>
          Model: {model.provenance?.origin} — {model.provenance?.description}
        </p>
        <p>
          Runtime: {configuration.runtime.provenance?.origin} —{" "}
          {configuration.runtime.provenance?.description}
        </p>
        <p>
          Estimator {result.estimator_version} · Record {prediction_id}
        </p>
        <ul>
          {result.compatibility.sources.map((source) => (
            <li key={source}>
              <a href={source} target="_blank" rel="noreferrer">
                Pinned upstream runtime documentation
              </a>
            </li>
          ))}
        </ul>
        <details>
          <summary>Exact inputs and byte counts</summary>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </details>
      </details>
    </article>
  );
}
