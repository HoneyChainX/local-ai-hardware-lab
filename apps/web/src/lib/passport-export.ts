import type { Passport, ResourceSummary } from "./passport";

/** Closed export projection: no arbitrary input labels, reasons, identifiers or raw requests. */
function resource(value: ResourceSummary) {
  return {
    used: value.used,
    capacity_bytes: value.capacity_bytes,
    required_bytes: value.required_bytes === null ? null : {
      lower: value.required_bytes.lower,
      upper: value.required_bytes.upper,
    },
    fit: value.fit,
    shortfall_lower_bytes: value.shortfall_lower_bytes,
    shortfall_upper_bytes: value.shortfall_upper_bytes,
  };
}

export function passportExport(value: Passport) {
  return {
    format: "runatlas-workload-summary-v1",
    estimator_version: value.estimator_version,
    hardware_origin: value.hardware_origin,
    model_origin: value.model_origin,
    runtime_origin: value.runtime_origin,
    context_tokens: value.context_tokens,
    concurrent_requests: value.concurrent_requests,
    ram: resource(value.ram),
    gpu: resource(value.gpu),
    readiness: value.readiness,
    theoretical_fit: value.theoretical_fit,
    compatibility_status: value.compatibility_status,
    evidence: "experimental",
    verified_execution: false,
    limitations: "Declared workload summary only. Not a benchmark, certification, or purchase recommendation. Does not contain enough inputs to reproduce the estimate.",
  };
}

export function downloadPassport(value: Passport) {
  const data = JSON.stringify(passportExport(value), null, 2) + "\n";
  const url = URL.createObjectURL(new Blob([data], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "runatlas-hardware-passport.json";
  document.body.appendChild(link);
  try {
    link.click();
  } finally {
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}
