import { z } from "zod";

// Validate the fields the UI reads before accepting a response. Preserve the original
// JSON (including all other input metadata) for the exact reproducibility view.
const bytes = z.number().int().min(0).max(Number.MAX_SAFE_INTEGER);
const range = z
  .object({ lower: bytes, upper: bytes })
  .refine((v) => v.lower <= v.upper);
const fit = z.enum(["fits", "exceeds", "borderline", "unknown"]);
const provenance = z
  .object({
    origin: z.enum(["synthetic", "user_supplied"]),
    description: z.string(),
  })
  .optional();
const budget = z.object({
  used: z.boolean(),
  capacity_bytes: bytes.nullable(),
  components: z.record(z.string(), range.nullable()),
  allocation_bytes: range.nullable(),
  required_bytes: range.nullable(),
  remaining_bytes: z
    .object({ lower: z.number().int(), upper: z.number().int() })
    .refine((v) => v.lower <= v.upper)
    .nullable(),
  fit,
});
export const predictionView = z.object({
  prediction_id: z
    .string()
    .regex(/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i),
  result: z.object({
    estimator_version: z.string(),
    inputs: z.object({
      configuration: z.object({
        hardware: z.object({ label: z.string(), provenance }),
        runtime: z.object({
          backend: z.string().nullish(),
          version: z.string().nullish(),
          provenance,
        }),
      }),
      model: z.object({
        label: z.string(),
        revision: z.string().nullish(),
        provenance,
      }),
      workload: z.object({ context_tokens: z.number().int().positive() }),
    }),
    gpu: budget,
    ram: budget,
    kv_cache_bytes: bytes.nullable(),
    kv_cache_baseline_bytes: bytes.nullable(),
    kv_cache_allocation_bytes: range.nullable(),
    allocated_context_tokens_per_request: z
      .number()
      .int()
      .positive()
      .nullable(),
    kv_allocation_policy: z.string(),
    theoretical_fit: fit,
    fit_state: z.enum([
      "supported",
      "supported_with_offload",
      "unlikely",
      "unknown_unsupported",
    ]),
    compatibility: z.object({
      status: z.enum(["documented", "unsupported", "unknown"]),
      reasons: z.array(z.string()),
      sources: z.array(
        z
          .string()
          .url()
          .refine((s) => /^https?:\/\//.test(s)),
      ),
    }),
    evidence: z.object({
      level: z.literal("experimental"),
      description: z.string(),
    }),
    warnings: z.array(z.string()),
    assumptions: z.array(z.string()),
    missing_fields: z.array(z.string()),
  }),
});

export const comparisonView = z.object({
  predictions: z.array(predictionView).min(2).max(10),
});
