import test from "node:test";
import assert from "node:assert/strict";
import { calculateMemory, calculateCost, GIB, inspectLocalReport } from "../public/engine.mjs";
const input = {artifact:4,layers:32,heads:8,dimension:128,context:4096,slots:1,dtype:2,policy:"padded",weights:"gpu",split:0,kv:"gpu",ramLow:2.75,ramHigh:3.5,gpuLow:1.5,gpuHigh:2.5,aRam:32,aGpu:12,bRam:16,bGpu:6};
test("matches the existing synthetic GQA analytical budgets", () => {
  const result = calculateMemory(input);
  assert.equal(result.kv.upper, GIB/2);
  assert.equal(result.computers[0].gpu.lower, 6*GIB);
  assert.equal(result.computers[0].gpu.upper, 7*GIB);
  assert.equal(result.computers[0].ram.upper, 3.5*GIB);
  assert.equal(result.computers[0].fit,"fits");
  assert.equal(result.computers[1].fit,"borderline");
  assert.equal(result.compatibility,"not_assessed");
  assert.equal(result.verified_execution,false);
});
test("padded unified and per-slot range", () => {
  const result=calculateMemory({...input,context:257,slots:2});
  assert.equal(result.kv.lower, 2*32*8*128*2*768);
  assert.equal(result.kv.upper, 2*32*8*128*2*1024);
});
test("split, CPU only and unknown are explicit", () => {
  const result=calculateMemory({...input,weights:"split",split:3,kv:"cpu",aGpu:6});
  assert.equal(result.computers[0].gpu.upper,5.5*GIB);
  assert.equal(result.computers[0].ram.upper,5*GIB);
  assert.equal(calculateMemory({...input,aGpu:""}).computers[0].fit,"unknown");
  assert.equal(calculateMemory({...input,weights:"cpu",kv:"cpu",aGpu:""}).computers[0].gpu.fit,"not_used");
  assert.equal(calculateMemory({...input,aGpu:1}).computers[0].fit,"exceeds");
});
test("rejects invalid inputs and bounds", () => {
  for(const patch of [{artifact:""},{layers:0},{dtype:3},{weights:"split",split:5},{gpuLow:4},{context:1e7},{aGpu:-1},{slots:1.5}]) assert.throws(()=>calculateMemory({...input,...patch}));
});
test("cost is explicit", () => {
  assert.deepEqual(calculateCost({purchase:1000,watts:250,hours:100,rate:0.6,currency:"ils"}),{currency:"ILS",kwh:25,electricity:15,total:1015,evidence:"caller_supplied_scenario"});
  assert.throws(()=>calculateCost({purchase:"",watts:250,hours:100,rate:0.6,currency:"ILS"}));
});

test("local discovery profile is closed and totals are not usable capacity",()=>{
  const profile={os:"linux",cpu_architecture:"x86_64",os_reported_total_ram_bytes:32*GIB,usable_ram_bytes:null,usable_vram_bytes:null,graphics_devices:[{vendor:"amd",reported_vram_total_bytes:16*GIB,evidence:"linux_sysfs_unverified"}],graphics_status:"partial",evidence:"local_os_reported_unverified"};
  const imported=inspectLocalReport(profile);
  assert.equal(imported.totalRam,32*GIB);
  assert.equal(imported.graphics[0].total,16*GIB);
  assert.equal(imported.usable_ram_bytes,undefined);
  assert.throws(()=>inspectLocalReport({...profile,serial:"private"}));
  assert.throws(()=>inspectLocalReport({...profile,usable_ram_bytes:32*GIB}));
  assert.throws(()=>inspectLocalReport({...profile,graphics_devices:[{...profile.graphics_devices[0],vendor:"<script>"}]}));
});
test("workload passport is read-only and experimental",()=>{
  const r={used:true,capacity_bytes:12*GIB,required_bytes:{lower:6*GIB,upper:7*GIB},fit:"fits",shortfall_lower_bytes:0,shortfall_upper_bytes:0};
  const p={format:"runatlas-workload-summary-v1",estimator_version:"0.1.1",hardware_origin:"synthetic",model_origin:"synthetic",runtime_origin:"synthetic",context_tokens:4096,concurrent_requests:1,ram:r,gpu:r,readiness:"conditional_fit",theoretical_fit:"fits",compatibility_status:"documented",evidence:"experimental",verified_execution:false,limitations:"Not verified."};
  const imported=inspectLocalReport(p);
  assert.equal(imported.kind,"passport");
  assert.equal(imported.origin,"synthetic");
  assert.throws(()=>inspectLocalReport({...p,verified_execution:true}));
});

test("Windows registry inventory stays unverified and carries no usable VRAM",()=>{
  const p={os:"windows",cpu_architecture:"x86_64",cpu_model:"Intel(R) Core(TM) i7",os_reported_total_ram_bytes:32*GIB,usable_ram_bytes:null,usable_vram_bytes:null,graphics_devices:[{vendor:"nvidia",model:"NVIDIA GeForce RTX 4070",reported_vram_total_bytes:null,evidence:"windows_registry_unverified"}],graphics_status:"partial",evidence:"local_os_reported_unverified"};
  const report=inspectLocalReport(p);
  assert.equal(report.cpuModel,p.cpu_model);
  assert.equal(report.graphics[0].model,p.graphics_devices[0].model);
  assert.equal(report.graphics[0].total,null);
  assert.throws(()=>inspectLocalReport({...p,cpu_model:"<script>"}));
  assert.throws(()=>inspectLocalReport({...p,graphics_devices:[{...p.graphics_devices[0],reported_vram_total_bytes:8*GIB}]}));
});
