import test from "node:test";
import assert from "node:assert/strict";
import { calculateMemory, calculateCost, GIB } from "../public/engine.mjs";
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
