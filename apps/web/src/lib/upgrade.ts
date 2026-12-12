import { GiB } from "./api";
import type { ResourceSummary } from "./passport";

export const MAX_CAPACITY_GIB = 2 ** 20;

/** Change only capacity; never infer compatibility, actual upgradeability or performance. */
export function capacityScenario(resource: ResourceSummary, proposedGiB: string) {
  if (!resource.used || resource.capacity_bytes === null || resource.required_bytes === null) {
    return null;
  }
  const current = resource.capacity_bytes;
  let capacity = current;
  if (proposedGiB !== "") {
    if (!/^\d{1,7}$/.test(proposedGiB)) throw new Error("Enter whole GiB.");
    const gib = Number(proposedGiB);
    if (gib > MAX_CAPACITY_GIB || gib * GiB < current) {
      throw new Error("Proposed capacity must be at least the current capacity and at most 1 PiB.");
    }
    capacity = gib * GiB;
  }
  const required = resource.required_bytes;
  return {
    capacity,
    additional_bytes: capacity - current,
    lower_shortfall: Math.max(0, required.lower - capacity),
    upper_shortfall: Math.max(0, required.upper - capacity),
    fit: required.upper <= capacity ? "fits" :
      required.lower > capacity ? "exceeds" : "borderline",
  } as const;
}
