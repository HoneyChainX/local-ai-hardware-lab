import { expect, it } from "vitest";
import { GiB } from "@/lib/api";
import type { ResourceSummary } from "@/lib/passport";
import { capacityScenario } from "@/lib/upgrade";

const resource: ResourceSummary = {
  used: true, capacity_bytes: 12 * GiB,
  required_bytes: { lower: 14 * GiB, upper: 16 * GiB },
  fit: "exceeds", shortfall_lower_bytes: 2 * GiB, shortfall_upper_bytes: 4 * GiB,
};

it("compares capacity without changing memory requirements", () => {
  expect(capacityScenario(resource, "")?.upper_shortfall).toBe(4 * GiB);
  expect(capacityScenario(resource, "15")).toEqual({
    capacity: 15 * GiB, additional_bytes: 3 * GiB,
    lower_shortfall: 0, upper_shortfall: GiB, fit: "borderline",
  });
  expect(capacityScenario(resource, "16")?.fit).toBe("fits");
});

it("preserves unknown and unused resources", () => {
  expect(capacityScenario({ ...resource, capacity_bytes: null }, "16")).toBeNull();
  expect(capacityScenario({ ...resource, required_bytes: null }, "16")).toBeNull();
  expect(capacityScenario({ ...resource, used: false }, "16")).toBeNull();
});

it("rejects decreasing, fractional and excessive capacities", () => {
  for (const invalid of ["8", "12.5", "1e3", "1048577", "-1"]) {
    expect(() => capacityScenario(resource, invalid)).toThrow();
  }
});
