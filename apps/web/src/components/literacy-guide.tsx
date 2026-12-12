/** Educational explanations, not device detection or runtime recommendations. */

import { Academy } from "./academy";

const concepts = [
  {
    title: "RAM and VRAM",
    body: "System memory and graphics memory are different resources. Dedicated VRAM capacity is not the same as currently usable VRAM; unified memory requires separate accounting.",
  },
  {
    title: "Model weights and precision",
    body: "Artifact size matters, but runtime allocations can differ. Lower precision may reduce memory requirements with quality and compatibility trade-offs. Do not infer quality from size alone.",
  },
  {
    title: "Context and KV cache",
    body: "Longer context and additional concurrent requests can increase cache memory. The result depends on the model architecture, runtime and allocation policy.",
  },
  {
    title: "Compatibility and evidence",
    body: "A model fitting in memory is not proof that it can execute, or that it will run quickly. Check runtime support and distinguish estimates from actual measurements.",
  },
  {
    title: "Energy and practical capability",
    body: "Compute consumes time and energy. A suitable configuration balances the task, available resources, privacy and cost. The largest or most expensive device is not always necessary.",
  },
  {
    title: "Read unknowns as information",
    body: "Missing metadata or unsupported configurations are reasons to investigate, not invitations to invent numbers. Review every assumption before acting on an estimate.",
  },
];

export function LiteracyGuide() {
  return (
    <details className="literacy-guide">
      <summary>Learn the foundations of AI hardware literacy</summary>
      <p>
        Knowing how to use AI is only part of the picture. Knowing what your
        hardware can support helps you choose the right approach for your task.
      </p>
      <div className="literacy-grid">
        {concepts.map((concept) => (
          <div key={concept.title}>
            <h3>{concept.title}</h3>
            <p>{concept.body}</p>
          </div>
        ))}
      </div>
      <Academy />
    </details>
  );
}
