import { z } from "zod";

export const modes = {
  compatibility: "/compatibility",
  recommend: "/models/recommend",
  optimize: "/configurations/optimize",
  cost: "/cost",
} as const;

export type DeveloperMode = keyof typeof modes;

const fit = z.enum(["fits", "exceeds", "borderline", "unknown"]);
const fitState = z.enum([
  "supported", "supported_with_offload", "unlikely", "unknown_unsupported",
]);
const assessment = z.object({
  estimator_version: z.string(),
  compatibility: z.object({
    status: z.enum(["documented", "unsupported", "unknown"]),
    reasons: z.array(z.string()),
    sources: z.array(z.string()),
  }),
  theoretical_fit: fit,
  fit_state: fitState,
  missing_fields: z.array(z.string()),
  evidence: z.literal("experimental"),
  saved: z.literal(false),
});
const index = z.number().int().min(0).max(31);
const bytes = z.number().int().min(0).max(Number.MAX_SAFE_INTEGER).nullable();
const modelDecision = z.object({
  index,
  model: z.object({ label: z.string() }),
  disposition: z.enum(["conditional_candidate", "excluded", "needs_evidence", "invalid"]),
  assessment: assessment.nullable(),
});
const configDecision = z.object({
  index,
  context_tokens: z.number().int().positive(),
  gpu_required_upper: bytes,
  ram_required_upper: bytes,
  fit_state: fitState,
  comparison_group: index,
  pareto_candidate: z.boolean(),
  evidence: z.literal("experimental"),
  assessment,
});
const decimal = z.string().regex(/^\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$/);
const cost = z.object({
  purchase_price: decimal,
  price_date: z.string(),
  currency: z.string().regex(/^[A-Z]{3}$/),
  energy_kwh: decimal,
  energy_cost: decimal,
  total_cost: decimal,
  throughput_per_currency: z.null(),
  performance_status: z.literal("qualified_comparable_evidence_unavailable"),
  evidence: z.literal("caller_supplied_scenario"),
});

export type Assessment = z.infer<typeof assessment>;
export type ModelDecision = z.infer<typeof modelDecision>;
export type ConfigDecision = z.infer<typeof configDecision>;
export type CostResult = z.infer<typeof cost>;

export type DeveloperResult =
  | { mode: "compatibility"; data: Assessment }
  | { mode: "recommend"; data: ModelDecision[] }
  | { mode: "optimize"; data: ConfigDecision[] }
  | { mode: "cost"; data: CostResult };

function countRows(value: unknown, count: unknown): boolean {
  return Array.isArray(value) && Array.isArray(count) &&
    value.length === count.length &&
    value.every((row, i) => row?.index === i);
}

export async function runDeveloper(mode: DeveloperMode, text: string): Promise<DeveloperResult> {
  const body: unknown = JSON.parse(text);
  if (!body || typeof body !== "object" || Array.isArray(body)) {
    throw new Error("Enter a JSON object.");
  }
  const request = body as Record<string, unknown>;
  const serialized = JSON.stringify(body, (_key, value) => {
    if (typeof value === "number" && (!Number.isFinite(value) ||
      (Number.isInteger(value) && !Number.isSafeInteger(value)))) {
      throw new Error("Input contains an unsafe number.");
    }
    return value;
  });
  if (new TextEncoder().encode(serialized).length > 256 * 1024) {
    throw new Error("Request exceeds 256 KiB.");
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch("/api/developer/v1" + modes[mode], {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: serialized,
      signal: controller.signal,
    });
    if (!response.ok) throw new Error("Developer API rejected the request.");
    const payload: unknown = await response.json();
    if (mode === "compatibility") return { mode, data: assessment.parse(payload) };
    if (mode === "recommend") {
      const data = z.array(modelDecision).min(1).max(32).parse(payload);
      if (!countRows(data, request.models)) throw new Error("Mismatched model results.");
      return { mode, data };
    }
    if (mode === "optimize") {
      const data = z.array(configDecision).min(1).max(32).parse(payload);
      if (!countRows(data, request.candidates)) throw new Error("Mismatched configuration results.");
      if (data.some((row) => row.pareto_candidate &&
        (row.assessment.compatibility.status !== "documented" ||
         row.assessment.theoretical_fit !== "fits" ||
         !["supported", "supported_with_offload"].includes(row.fit_state) ||
         row.gpu_required_upper === null || row.ram_required_upper === null))) {
        throw new Error("Inconsistent frontier evidence.");
      }
      return { mode, data };
    }
    return { mode, data: cost.parse(payload) };
  } finally {
    clearTimeout(timer);
  }
}
