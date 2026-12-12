import { calculateMemory, calculateCost, GIB } from "./engine.mjs";
const form = document.querySelector("#memory-form");
const output = document.querySelector("#memory-result");
const status = document.querySelector("#memory-status");
const exportButton = document.querySelector("#export");
let result = null;
let edited = false;
const fmt = value => value === null ? "Unknown" : (value / GIB).toLocaleString("en-US", { maximumFractionDigits: 4 }) + " GiB";
const fitLabel = { fits:"Fits the declared memory budget", exceeds:"Memory shortfall", borderline:"Borderline", unknown:"Unknown capacity", not_used:"Not used" };
function clear() {
  result = null;
  output.replaceChildren(); output.hidden = true;
  exportButton.hidden = true;
}
function paragraph(parent, value) {
  const p = document.createElement("p"); p.textContent = value; parent.append(p);
}
form.addEventListener("input", () => { edited = true; clear(); status.textContent = "Inputs changed. Calculate again."; });
form.addEventListener("reset", () => { edited = false; clear(); status.textContent = "Synthetic teaching inputs restored."; });
form.addEventListener("submit", event => {
  event.preventDefault(); clear();
  try {
    result = { ...calculateMemory(Object.fromEntries(new FormData(form))), input_origin: edited ? "user_edited_assumptions" : "synthetic_teaching_example" };
    status.textContent = "Experimental · " + (edited ? "User-edited assumptions" : "Synthetic example") + " · Compatibility not assessed · KV range: " + fmt(result.kv.lower) + " – " + fmt(result.kv.upper);
    for (const computer of result.computers) {
      const box = document.createElement("article"); box.className = "result-card";
      const h = document.createElement("h3"); h.textContent = "Computer " + computer.computer + " — " + fitLabel[computer.fit]; box.append(h);
      for (const [name, value] of [["RAM",computer.ram],["Dedicated VRAM",computer.gpu]]) {
        paragraph(box, name + ": " + fitLabel[value.fit] + " · Capacity " + fmt(value.capacity) + " · Required " + fmt(value.lower) + " – " + fmt(value.upper) + " · Upper shortfall " + (value.used ? fmt(value.shortfall_upper) : "Not applicable"));
      }
      output.append(box);
    }
    output.hidden = false; exportButton.hidden = false;
  } catch (error) { status.textContent = error instanceof Error ? error.message : "Calculation unavailable."; }
});
exportButton.addEventListener("click", () => {
  if (!result) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2) + "\n"], {type:"application/json"}));
  const link = document.createElement("a"); link.href = url; link.download = "runatlas-web-workload.json"; document.body.append(link);
  link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
const cost = document.querySelector("#cost-form");
const costResult = document.querySelector("#cost-result");
cost.addEventListener("input", () => { costResult.textContent = ""; });
cost.addEventListener("submit", event => {
  event.preventDefault();
  try {
    const value = calculateCost(Object.fromEntries(new FormData(cost)));
    const money = n => n.toLocaleString("en-US", { maximumFractionDigits: 2 }) + " " + value.currency;
    costResult.textContent = "Energy: " + value.kwh.toLocaleString("en-US", {maximumFractionDigits: 3}) + " kWh · Electricity: " + money(value.electricity) + " · Total: " + money(value.total);
  } catch(error) { costResult.textContent = error instanceof Error ? error.message : "Calculation unavailable."; }
});
