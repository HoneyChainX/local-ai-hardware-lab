import { z } from "zod";
import type { SimulationRequest } from "./api";

const bytes = z.number().int().min(0).max(Number.MAX_SAFE_INTEGER);
const fit = z.enum(["fits", "exceeds", "borderline", "unknown"]);
const resource = z.object({
  used: z.boolean(),
  capacity_bytes: bytes.nullable(),
  required_bytes: z.object({ lower: bytes, upper: bytes })
    .refine((v) => v.lower <= v.upper).nullable(),
  fit,
  shortfall_lower_bytes: bytes.nullable(),
  shortfall_upper_bytes: bytes.nullable(),
}).refine((v) => {
  if (!v.used || v.capacity_bytes === null || v.required_bytes === null) {
    return v.shortfall_lower_bytes === null && v.shortfall_upper_bytes === null;
  }
  return v.shortfall_lower_bytes === Math.max(0, v.required_bytes.lower - v.capacity_bytes)
    && v.shortfall_upper_bytes === Math.max(0, v.required_bytes.upper - v.capacity_bytes);
});
const origin = z.enum(["synthetic", "user_supplied"]);
const passport = z.object({
  schema_version: z.literal("1"),
  estimator_version: z.string(),
  hardware_origin: origin,
  model_origin: origin,
  runtime_origin: origin,
  context_tokens: z.number().int().positive(),
  concurrent_requests: z.number().int().positive(),
  ram: resource,
  gpu: resource,
  theoretical_fit: fit,
  compatibility_status: z.enum(["documented", "unsupported", "unknown"]),
  readiness: z.enum(["conditional_fit", "memory_shortfall", "unsupported", "needs_evidence"]),
  missing_fields: z.array(z.string()),
  compatibility_reasons: z.array(z.string()),
  review_steps: z.array(z.string()),
  evidence: z.literal("experimental"),
  verified_execution: z.literal(false),
  saved: z.literal(false),
}).refine((v) => v.readiness !== "conditional_fit" ||
  (v.theoretical_fit === "fits" && v.compatibility_status === "documented" && !v.missing_fields.length));

export type Passport = z.infer<typeof passport>;
export type ResourceSummary = z.infer<typeof resource>;

export async function createPassport(request: SimulationRequest): Promise<Passport> {
  const body = JSON.stringify(request, (_key, value) => {
    if (typeof value === "number" && (!Number.isFinite(value) || Math.abs(value) > Number.MAX_SAFE_INTEGER)) {
      throw new Error("Unsafe number");
    }
    return value;
  });
  if (new TextEncoder().encode(body).length > 256 * 1024) throw new Error("Request too large");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch("/api/developer/v1/passport", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body, signal: controller.signal,
    });
    if (!response.ok) throw new Error("Passport unavailable");
    const result = passport.parse(await response.json());
    if (result.context_tokens !== request.workload.context_tokens ||
        result.concurrent_requests !== request.workload.concurrent_requests) {
      throw new Error("Passport workload mismatch");
    }
    return result;
  } finally {
    clearTimeout(timer);
  }
}
