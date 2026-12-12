import { expect, it } from "vitest";
import type { Passport } from "@/lib/passport";
import { passportExport } from "@/lib/passport-export";

it("projects a reduced workload summary without labels or arbitrary reasons", () => {
  const resource = {
    used: true, capacity_bytes: 100,
    required_bytes: { lower: 110, upper: 120 },
    fit: "exceeds" as const, shortfall_lower_bytes: 10, shortfall_upper_bytes: 20,
  };
  const data: Passport = {
    schema_version: "1", estimator_version: "0.1.1",
    hardware_origin: "synthetic", model_origin: "synthetic", runtime_origin: "synthetic",
    context_tokens: 4096, concurrent_requests: 1, gpu: resource, ram: resource,
    theoretical_fit: "exceeds", compatibility_status: "documented",
    readiness: "memory_shortfall", missing_fields: [],
    compatibility_reasons: ["private-canary"], review_steps: ["private-canary"],
    evidence: "experimental", verified_execution: false, saved: false,
  };
  const result = passportExport(data);
  expect(result.gpu.shortfall_upper_bytes).toBe(20);
  expect(result.evidence).toBe("experimental");
  expect(result.verified_execution).toBe(false);
  expect(JSON.stringify(result)).not.toContain("private-canary");
});
