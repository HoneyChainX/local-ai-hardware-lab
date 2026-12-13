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
  document.querySelector("#overview-analysis").textContent = "Not calculated";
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
      const box = document.createElement("article"); box.className = "result-card"; box.dataset.fit=computer.fit;
      const h = document.createElement("h3"); h.textContent = "Computer " + computer.computer + " — " + fitLabel[computer.fit]; box.append(h);
      for (const [name, value] of [["RAM",computer.ram],["Dedicated VRAM",computer.gpu]]) {
        renderResource(box,name,value);
      }
      output.append(box);
    }
    output.hidden = false; exportButton.hidden = false;
    document.querySelector("#overview-analysis").textContent = "Comparison ready";
    document.querySelector("#results").scrollIntoView({block:"start"});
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
const costCards=document.querySelector("#cost-cards");
cost.addEventListener("input", () => { costResult.textContent = ""; costCards.hidden=true; costCards.replaceChildren(); });
cost.addEventListener("submit", event => {
  event.preventDefault();
  try {
    const value = calculateCost(Object.fromEntries(new FormData(cost)));
    const money = n => n.toLocaleString("en-US", { maximumFractionDigits: 2 }) + " " + value.currency;
    costResult.textContent = "Energy: " + value.kwh.toLocaleString("en-US", {maximumFractionDigits: 3}) + " kWh · Electricity: " + money(value.electricity) + " · Total: " + money(value.total);
    costCards.replaceChildren();
    for(const [label, amount] of [["Energy",value.kwh.toLocaleString("en-US",{maximumFractionDigits:3})+" kWh"],["Electricity",money(value.electricity)],["Total scenario cost",money(value.total)]]) {const card=document.createElement("article");const title=document.createElement("span");title.className="metric-label";title.textContent=label;const strong=document.createElement("strong");strong.textContent=amount;card.append(title,strong);costCards.append(card);}
    costCards.hidden=false;
  } catch(error) { costCards.hidden=true; costCards.replaceChildren(); costResult.textContent = error instanceof Error ? error.message : "Calculation unavailable."; }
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
  document.querySelector("#overview-profile").textContent="Not imported";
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
    document.querySelector("#overview-profile").textContent=profile.kind==="hardware"?"Local report":"Passport";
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

function renderResource(parent,name,value) {
  const section=document.createElement("div");section.className="resource-block";
  const header=document.createElement("div");header.className="resource-title";
  const label=document.createElement("strong");label.textContent=name;
  const state=document.createElement("span");state.textContent=fitLabel[value.fit];header.append(label,state);section.append(header);
  if(value.used && value.capacity!==null){
    const meter=document.createElement("meter");
    meter.min=0;meter.max=Math.max(value.upper,value.capacity,1);meter.value=value.upper;
    meter.setAttribute("aria-label",name+" upper requirement on shared capacity scale");
    section.append(meter);
    paragraph(section,"Upper requirement "+fmt(value.upper)+" / capacity "+fmt(value.capacity));
  }
  const dl=document.createElement("dl");dl.className="resource-values";
  for(const [key,val] of [["Capacity",fmt(value.capacity)],["Required",value.used?fmt(value.lower)+" – "+fmt(value.upper):"Not applicable"],["Upper shortfall",value.used?fmt(value.shortfall_upper):"Not applicable"]]){
    const cell=document.createElement("div"),dt=document.createElement("dt"),dd=document.createElement("dd");
    dt.textContent=key;dd.textContent=val;cell.append(dt,dd);dl.append(cell);
  }
  section.append(dl);parent.append(section);
}
const presets={
  compact:{artifact:4,layers:32,heads:8,dimension:128,context:4096,slots:1,dtype:2},
  long:{artifact:4,layers:32,heads:8,dimension:128,context:16384,slots:1,dtype:2},
  large:{artifact:12,layers:40,heads:8,dimension:128,context:8192,slots:1,dtype:2}
};
for(const button of document.querySelectorAll("[data-preset]")){
  button.addEventListener("click",()=>{
    const preset=presets[button.dataset.preset];if(!preset)return;
    for(const [name,value] of Object.entries(preset))form.elements.namedItem(name).value=String(value);
    edited=true;clear();status.textContent="Synthetic teaching scenario loaded. Review placement and overhead, then calculate again.";
  });
}
const theme=document.querySelector("#theme-toggle");
theme.addEventListener("click",()=>{
  const light=document.documentElement.dataset.theme!=="light";
  document.documentElement.dataset.theme=light?"light":"dark";
  theme.setAttribute("aria-pressed",String(light));theme.textContent=light?"Dark theme":"Light theme";
});
const navLinks=[...document.querySelectorAll('.sidebar nav a[href^="#"]')];
function activeLink(){
  const hash=location.hash||"#overview";
  for(const link of navLinks){if(link.getAttribute("href")===hash)link.setAttribute("aria-current","location");else link.removeAttribute("aria-current");}
}
window.addEventListener("hashchange",activeLink);activeLink();
