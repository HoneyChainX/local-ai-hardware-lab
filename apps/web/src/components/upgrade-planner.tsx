"use client";

import { useState } from "react";
import { formatBytes, formatRange, GiB } from "@/lib/api";
import type { Passport, ResourceSummary } from "@/lib/passport";
import { capacityScenario, MAX_CAPACITY_GIB } from "@/lib/upgrade";

function CapacityOption({ name, value }: { name: string; value: ResourceSummary }) {
  const [proposed, setProposed] = useState("");
  if (!value.used) return <div><h4>{name}</h4><p>Not used by this allocation.</p></div>;
  if (value.capacity_bytes === null || value.required_bytes === null) {
    return <div><h4>{name}</h4><p>Unknown capacity or requirement. Resolve the missing evidence first.</p></div>;
  }
  let scenario: ReturnType<typeof capacityScenario> = null;
  try { scenario = capacityScenario(value, proposed); } catch { /* invalid input */ }
  return (
    <div className="passport-resource">
      <h4>{name}</h4>
      <p>Current: {formatBytes(value.capacity_bytes)} · Required: {formatRange(value.required_bytes)}</p>
      <label>{name} proposed capacity (GiB)
        <input type="number" min={Math.ceil(value.capacity_bytes / GiB)}
          max={MAX_CAPACITY_GIB} step={1} value={proposed}
          placeholder="Keep current capacity"
          onChange={(event) => setProposed(event.target.value)} />
      </label>
      {scenario ? (
        <dl>
          <dt>Additional capacity</dt><dd>{formatBytes(scenario.additional_bytes)}</dd>
          <dt>Remaining shortfall range</dt><dd>{formatRange({
            lower: scenario.lower_shortfall, upper: scenario.upper_shortfall,
          })}</dd>
          <dt>Conditional memory fit</dt><dd>{scenario.fit}</dd>
        </dl>
      ) : <p role="alert">Enter a whole GiB capacity no smaller than the declared current capacity.</p>}
    </div>
  );
}

export function UpgradePlanner({ passport }: { passport: Passport }) {
  return (
    <details>
      <summary>Explore capacity alternatives</summary>
      <p className="hint">Hypothetical capacity-only comparison. The model, workload, placement
        and overhead estimates stay fixed. A larger capacity does not establish device
        upgradeability, runtime compatibility, quality or speed. Blank inputs retain current capacity.</p>
      <p>Original runtime compatibility: {passport.compatibility_status}. Not requalified.</p>
      <div className="literacy-grid">
        <CapacityOption name="System RAM" value={passport.ram} />
        <CapacityOption name="GPU memory" value={passport.gpu} />
      </div>
      <p className="hint">Check the physical device, available memory, software and measurements
        before deciding whether an upgrade is useful. No purchase recommendation is made.</p>
    </details>
  );
}
