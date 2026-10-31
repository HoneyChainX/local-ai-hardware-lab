import type { components } from "./api.generated";
import { comparisonView, predictionView } from "./response";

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
  const body = JSON.stringify(request, (_key, value) => {
    if (
      typeof value === "number" &&
      (!Number.isFinite(value) || Math.abs(value) > Number.MAX_SAFE_INTEGER)
    ) {
      throw new Error(
        "Input numbers must be finite and within the supported numeric range.",
      );
    }
    return value;
  });
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15_000);
  const timeoutMessage =
    "The request timed out. Its save status is unknown; check the service before retrying.";
  try {
    let response: Response;
    try {
      response = await fetch(`/api/v1/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
        signal: controller.signal,
      });
    } catch {
      throw new Error(
        controller.signal.aborted
          ? timeoutMessage
          : "The service could not be reached. The save status is unknown; check the API and database.",
      );
    }
    if (!response.ok) {
      if (response.status === 422) {
        let payload;
        try {
          payload = await response.json();
        } catch {
          throw new Error(
            "The service returned an invalid error response. No result could be confirmed.",
          );
        }
        const detail =
          payload && typeof payload === "object" ? payload.detail : null;
        const messages = Array.isArray(detail)
          ? detail
              .filter((error) => error && typeof error.msg === "string")
              .map((error) => error.msg)
              .join("; ")
          : typeof detail === "string"
            ? detail
            : "Check the input values.";
        throw new Error(`Please correct the inputs: ${messages}`);
      }
      throw new Error(
        "The service is unavailable. Check the API, database, and migrations; no result could be confirmed.",
      );
    }
    try {
      const payload = await response.json();
      (mode === "simulate" ? predictionView : comparisonView).parse(payload);
      if (mode === "compare") {
        const predictions = (payload as CompareResponse).predictions;
        const shared = (prediction: PredictionResponse) =>
          JSON.stringify(
            {
              model: prediction.result.inputs.model,
              workload: prediction.result.inputs.workload,
            },
            (_key, value) =>
              value && typeof value === "object" && !Array.isArray(value)
                ? Object.fromEntries(
                    Object.entries(value).sort(([a], [b]) =>
                      a.localeCompare(b),
                    ),
                  )
                : value,
          );
        if (
          predictions.length !==
            (request as CompareRequest).configurations.length ||
          predictions.some(
            (prediction) => shared(prediction) !== shared(predictions[0]),
          )
        ) {
          throw new Error("Inconsistent comparison workload");
        }
      }
      return mode === "simulate"
        ? [payload as PredictionResponse]
        : (payload as CompareResponse).predictions;
    } catch {
      throw new Error(
        controller.signal.aborted
          ? timeoutMessage
          : "The service returned an invalid result. No result could be confirmed; check that API and UI versions match.",
      );
    }
  } finally {
    clearTimeout(timer);
  }
}

export const GiB = 2 ** 30;
export function formatBytes(value: number | null | undefined): string {
  if (value != null && value !== 0 && Math.abs(value) < GiB / 1000) {
    return `${value.toLocaleString("en-US")} ${Math.abs(value) === 1 ? "byte" : "bytes"}`;
  }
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
