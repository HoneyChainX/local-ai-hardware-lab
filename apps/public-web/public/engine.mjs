// Browser-only educational subset of the Python estimator. Apache-2.0.
// All capacities and overheads are explicitly declared; no device or compatibility probe.
export const GIB = 2 ** 30;
const MAX_BYTES = 2 ** 50;
function number(value, name, min, max, whole = false) {
  if (typeof value !== "number" && typeof value !== "string") throw new Error(name + " is required.");
  if (typeof value === "string" && !/^\d+(?:\.\d+)?$/.test(value.trim())) throw new Error(name + " is required and must be numeric.");
  const n = Number(value);
  if (!Number.isFinite(n) || n < min || n > max || (whole && !Number.isSafeInteger(n))) {
    throw new Error(name + " is out of range.");
  }
  return n;
}
function bounded(n) {
  if (!Number.isSafeInteger(n) || n < 0 || n > MAX_BYTES) throw new Error("Memory exceeds the supported analytical range.");
  return n;
}
function bytes(value, name, capacity = false) {
  const n = number(value, name, 0, 2 ** 20);
  return bounded(capacity ? Math.floor(n * GIB) : Math.ceil(n * GIB));
}
function optionalCapacity(value, name) {
  return value === "" || value == null ? null : bytes(value, name, true);
}
function range(a, b, name) {
  const lower = bytes(a, name + " lower"), upper = bytes(b, name + " upper");
  if (lower > upper) throw new Error(name + ": lower bound must not exceed upper bound.");
  return { lower, upper };
}
function budget(capacity, weights, kv, overhead, used = true) {
  const lower = bounded(weights + kv.lower + overhead.lower);
  const upper = bounded(weights + kv.upper + overhead.upper);
  const fit = !used ? "not_used" : capacity === null ? "unknown" :
    upper <= capacity ? "fits" : lower > capacity ? "exceeds" : "borderline";
  return { used, capacity, lower, upper, fit, shortfall_upper: !used || capacity === null ? null : Math.max(0, upper - capacity) };
}
export function calculateMemory(input) {
  const artifact = bytes(input.artifact, "Artifact size");
  if (artifact <= 0) throw new Error("Artifact size must be positive.");
  const layers = number(input.layers, "Layers", 1, 256, true);
  const heads = number(input.heads, "KV heads", 1, 256, true);
  const dimension = number(input.dimension, "Head dimension", 1, 1024, true);
  const context = number(input.context, "Context tokens", 1, 1000000, true);
  const slots = number(input.slots, "Concurrent requests", 1, 256, true);
  const dtype = number(input.dtype, "KV bytes per value", 2, 4, true);
  if (dtype !== 2 && dtype !== 4) throw new Error("Only f16/bf16 and f32 KV are modeled.");
  if (!["baseline", "padded"].includes(input.policy)) throw new Error("Choose a KV allocation policy.");
  if (!["cpu", "gpu", "split"].includes(input.weights) || !["cpu", "gpu"].includes(input.kv)) throw new Error("Choose placement.");
  const round = n => Math.ceil(n / 256) * 256;
  const factor = 2 * layers * heads * dimension * dtype;
  const lowTokens = input.policy === "padded" ? round(context * slots) : context * slots;
  const highTokens = input.policy === "padded" ? round(context) * slots : context * slots;
  const kv = { lower: bounded(factor * lowTokens), upper: bounded(factor * highTokens) };
  const gpuWeights = input.weights === "cpu" ? 0 : input.weights === "gpu" ? artifact : bytes(input.split, "GPU weight allocation");
  if (gpuWeights > artifact) throw new Error("GPU weight allocation exceeds artifact size.");
  const zero = { lower: 0, upper: 0 };
  const gpuUsed = input.weights !== "cpu" || input.kv === "gpu";
  const ramOverhead = range(input.ramLow, input.ramHigh, "RAM overhead");
  const gpuOverhead = gpuUsed ? range(input.gpuLow, input.gpuHigh, "GPU overhead") : zero;
  const computers = ["a", "b"].map(key => {
    const ram = budget(optionalCapacity(input[key + "Ram"], "RAM capacity"), artifact - gpuWeights, input.kv === "cpu" ? kv : zero, ramOverhead);
    const gpu = budget(optionalCapacity(input[key + "Gpu"], "VRAM capacity"), gpuWeights, input.kv === "gpu" ? kv : zero, gpuOverhead, gpuUsed);
    const fits = [ram.fit, gpu.fit];
    const fit = fits.includes("exceeds") ? "exceeds" : fits.includes("unknown") ? "unknown" : fits.includes("borderline") ? "borderline" : "fits";
    return { computer: key.toUpperCase(), ram, gpu, fit };
  });
  return { format: "runatlas-web-memory-v1", evidence: "experimental", verified_execution: false, compatibility: "not_assessed", kv, computers };
}
export function calculateCost(input) {
  const purchase = number(input.purchase, "Purchase price", 0, 1e9);
  const watts = number(input.watts, "Average system watts", 0, 100000);
  const hours = number(input.hours, "Total hours", 0, 1000000);
  const rate = number(input.rate, "Electricity tariff", 0, 100000);
  const currency = String(input.currency).trim().toUpperCase();
  if (!/^[A-Z]{3}$/.test(currency)) throw new Error("Enter a three-letter currency code.");
  const kwh = watts * hours / 1000;
  return { currency, kwh, electricity: kwh * rate, total: purchase + kwh * rate, evidence: "caller_supplied_scenario" };
}


// Closed projections of local report formats. Do not render arbitrary file text or infer usable memory.
function exactKeys(value, keys) {
  if (!value || typeof value !== "object" || Array.isArray(value) ||
      Object.keys(value).length !== keys.length || keys.some(k => !Object.hasOwn(value,k))) {
    throw new Error("Unexpected report schema.");
  }
}
function choice(value, values) {
  if (!values.includes(value)) throw new Error("Unexpected report value.");
  return value;
}
function reportedBytes(value) {
  if (value === null) return null;
  if (!Number.isSafeInteger(value) || value < 0 || value > MAX_BYTES) throw new Error("Invalid memory value.");
  return value;
}
export function inspectLocalReport(value) {
  if (value?.format === "runatlas-workload-summary-v1") {
    const resource = r => {
      exactKeys(r,["used","capacity_bytes","required_bytes","fit","shortfall_lower_bytes","shortfall_upper_bytes"]);
      if (typeof r.used !== "boolean") throw new Error("Invalid resource.");
      if (r.required_bytes !== null) {
        exactKeys(r.required_bytes,["lower","upper"]);
        if (reportedBytes(r.required_bytes.lower) === null || reportedBytes(r.required_bytes.upper) === null ||
            r.required_bytes.lower > r.required_bytes.upper) throw new Error("Invalid range.");
      }
      return {used:r.used, capacity:reportedBytes(r.capacity_bytes), required:r.required_bytes,
        fit:choice(r.fit,["fits","exceeds","borderline","unknown"]),
        shortfall:reportedBytes(r.shortfall_upper_bytes)};
    };
    exactKeys(value,["format","estimator_version","hardware_origin","model_origin","runtime_origin","context_tokens","concurrent_requests","ram","gpu","readiness","theoretical_fit","compatibility_status","evidence","verified_execution","limitations"]);
    if (value.evidence !== "experimental" || value.verified_execution !== false) throw new Error("Unexpected evidence.");
    for(const k of ["hardware_origin","model_origin","runtime_origin"]) choice(value[k],["synthetic","user_supplied"]);
    if (!Number.isSafeInteger(value.context_tokens) || value.context_tokens < 1 ||
        !Number.isSafeInteger(value.concurrent_requests) || value.concurrent_requests < 1) throw new Error("Invalid workload.");
    return {kind:"passport", origin:value.hardware_origin, context:value.context_tokens,
      readiness:choice(value.readiness,["conditional_fit","memory_shortfall","unsupported","needs_evidence"]),
      ram:resource(value.ram), gpu:resource(value.gpu)};
  }
  const keys=["os","cpu_architecture","os_reported_total_ram_bytes","usable_ram_bytes","usable_vram_bytes","graphics_devices","graphics_status","evidence"];
  if (value && Object.hasOwn(value,"cpu_model")) keys.push("cpu_model");
  exactKeys(value,keys);
  const modelName = name => {
    if (name == null) return null;
    if (typeof name !== "string" || !/^[A-Za-z0-9][A-Za-z0-9 ._()+,@/-]{0,119}$/.test(name)) throw new Error("Invalid model label.");
    return name;
  };
  if (value.evidence !== "local_os_reported_unverified" || value.usable_ram_bytes !== null ||
      value.usable_vram_bytes !== null || !Array.isArray(value.graphics_devices) || value.graphics_devices.length > 16) throw new Error("Unexpected discovery report.");
  return {kind:"hardware",os:choice(value.os,["linux","windows","darwin",null]),
    architecture:choice(value.cpu_architecture,["x86_64","x86","aarch64",null]),
    cpuModel:modelName(value.cpu_model), totalRam:reportedBytes(value.os_reported_total_ram_bytes),
    graphicsStatus:choice(value.graphics_status,["not_requested","unavailable","partial"]),
    graphics:value.graphics_devices.map(g=>{
      const fields=["vendor","reported_vram_total_bytes","evidence"];
      if(g && Object.hasOwn(g,"model")) fields.push("model");
      exactKeys(g,fields);
      if(!((g.evidence==="linux_sysfs_unverified" && value.os==="linux") ||
        (g.evidence==="windows_registry_unverified" && value.os==="windows" && g.reported_vram_total_bytes===null))) throw new Error("Unexpected graphics evidence.");
      return {vendor:choice(g.vendor,["nvidia","amd","intel","other"]),total:reportedBytes(g.reported_vram_total_bytes),
        model:modelName(g.model), evidence:g.evidence};
    })};
}
