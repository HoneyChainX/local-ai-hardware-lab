import { calculateMemory, calculateCost, GIB, inspectLocalReport } from "./engine.mjs";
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


const profileFile = document.querySelector("#profile-file");
const profileStatus = document.querySelector("#profile-status");
const profileResult = document.querySelector("#profile-result");
const profileApply = document.querySelector("#profile-apply");
const profileRam = document.querySelector("#profile-ram");
const profileGpu = document.querySelector("#profile-gpu");
let profile = null;
let selection = 0;
function clearProfile() {
  selection++;
  profile = null; profileResult.replaceChildren(); profileResult.hidden = true;
  profileApply.hidden = true; profileRam.value = ""; profileGpu.value = "";
  profileStatus.textContent = "No profile selected.";
}
document.querySelector("#clear-profile").addEventListener("click",()=>{
  profileFile.value = ""; clearProfile();
});
profileFile.addEventListener("change",async()=>{
  clearProfile();
  const token = selection;
  const file = profileFile.files?.[0];
  if(!file) return;
  try {
    if(file.size > 64*1024) throw new Error("File too large.");
    const candidate = inspectLocalReport(JSON.parse(await file.text()));
    if(token !== selection) return;
    profile = candidate;
    if(profile.kind === "hardware") {
      paragraph(profileResult, "OS: "+(profile.os??"Unknown")+" · CPU architecture: "+(profile.architecture??"Unknown"));
      if(profile.cpuModel) paragraph(profileResult, "Reported CPU model: "+profile.cpuModel);
      paragraph(profileResult, "Reported total RAM: "+fmt(profile.totalRam)+" · Usable RAM and VRAM not detected.");
      paragraph(profileResult, "Graphics discovery: "+profile.graphicsStatus);
      for(const gpu of profile.graphics) paragraph(profileResult, "Vendor: "+gpu.vendor+(gpu.model?" · "+gpu.model:"")+" · Reported total VRAM: "+fmt(gpu.total)+" · "+(gpu.evidence==="windows_registry_unverified"?"Registered driver entry, not verified active":"Linux sysfs report"));
      profileApply.hidden = false;
    } else {
      paragraph(profileResult, "Workload passport · "+profile.origin+" · "+profile.context+" context tokens");
      paragraph(profileResult, "Readiness: "+profile.readiness+" · Experimental, execution not verified.");
      for(const [name,r] of [["RAM",profile.ram],["VRAM",profile.gpu]]) {
        paragraph(profileResult,name+": "+r.fit+" · Capacity "+fmt(r.capacity)+" · Upper shortfall "+fmt(r.shortfall));
      }
    }
    profileResult.hidden = false;
    profileStatus.textContent = "Unverified local report. No data uploaded.";
  } catch {
    if(token===selection) profileStatus.textContent = "Unsupported or invalid RunAtlas JSON (maximum 64 KiB).";
  }
});
document.querySelector("#apply-profile").addEventListener("click",()=>{
  if(profile?.kind!=="hardware") return;
  for(const field of [profileRam,profileGpu]) {
    if(field.validity.badInput || (field.value!=="" && (!Number.isFinite(Number(field.value)) || Number(field.value)<0 || Number(field.value)>2**20))) {
      profileStatus.textContent = "Enter valid nonnegative capacities or leave unknown."; return;
    }
  }
  if(profile.totalRam!==null && profileRam.value!=="" && Number(profileRam.value)*GIB>profile.totalRam) {
    profileStatus.textContent = "Reviewed RAM cannot exceed the reported total."; return;
  }
  form.elements.namedItem("aRam").value=profileRam.value;
  form.elements.namedItem("aGpu").value=profileGpu.value;
  edited=true; clear(); status.textContent="Reviewed capacity assumptions applied. Calculate again.";
  profileStatus.textContent="Applied manually reviewed capacities to Computer A. No data uploaded.";
});
