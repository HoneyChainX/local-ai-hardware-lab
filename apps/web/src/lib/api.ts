import type { components } from "./api.generated";

export type SimulationRequest = components["schemas"]["SimulationRequest"];
export type Configuration = components["schemas"]["Configuration"];
export type ModelArtifact = components["schemas"]["ModelArtifact"];
export type Workload = components["schemas"]["Workload"];
export type Estimate = components["schemas"]["Estimate"];
export type ByteRange = components["schemas"]["ByteRange"];
export type PredictionResponse = components["schemas"]["PredictionResponse"];
export type CompareResponse = components["schemas"]["CompareResponse"];
export type CompareRequest = components["schemas"]["CompareRequest"];

export async function runEstimate(
  mode: "simulate" | "compare",
  request: SimulationRequest | CompareRequest,
): Promise<PredictionResponse[]> {
  let response: Response;
  try {
    response = await fetch(`/api/v1/${mode}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
  } catch {
    throw new Error(
      "The service could not be reached. Check that the API and database are running.",
    );
  }
  if (!response.ok) {
    if (response.status === 422) {
      const payload = await response.json();
      const messages = Array.isArray(payload.detail)
        ? payload.detail.map((error: { msg: string }) => error.msg).join("; ")
        : "Check the input values.";
      throw new Error(`Please correct the inputs: ${messages}`);
    }
    throw new Error(
      "The service is unavailable. Check the API, database, and migrations; no result was saved.",
    );
  }
  return mode === "simulate"
    ? [(await response.json()) as PredictionResponse]
    : ((await response.json()) as CompareResponse).predictions;
}

export const GiB = 2 ** 30;
export function formatBytes(value: number | null | undefined): string {
  return value == null
    ? "Unknown"
    : `${(value / GiB).toLocaleString("en-US", { maximumFractionDigits: 3 })} GiB`;
}
export function formatRange(value: ByteRange | null | undefined): string {
  if (!value) return "Unknown";
  return value.lower === value.upper
    ? formatBytes(value.lower)
    : `${formatBytes(value.lower)} – ${formatBytes(value.upper)}`;
}
