import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { buildWorker } from "../scripts/build-worker.mjs";
const revision="a".repeat(40);
test("reproducible fixed-route Worker serves exact public assets",async()=>{
  const code=buildWorker(revision);
  assert.equal(code,buildWorker(revision));
  const {default:worker}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
  for(const [path,file] of [["/","index.html"],["/style.css","style.css"],["/app.mjs","app.mjs"],["/engine.mjs","engine.mjs"]]){
    const response=worker.fetch(new Request("https://example.test"+path));
    assert.equal(response.status,200);
    assert.equal(response.headers.get("X-RunAtlas-Revision"),revision);
    assert.match(response.headers.get("Content-Security-Policy"),/connect-src 'none'/);
    assert.equal(await response.text(),readFileSync(new URL("../public/"+file,import.meta.url),"utf8"));
    const head=worker.fetch(new Request("https://example.test"+path,{method:"HEAD"}));
    assert.equal(head.status,200);
    assert.equal(await head.text(),"");
  }
  for(const path of ["/_headers","/api/developer/v1/passport","/constructor","/.env"]){
    assert.equal(worker.fetch(new Request("https://example.test"+path)).status,404);
  }
  assert.equal(worker.fetch(new Request("https://example.test/",{method:"POST",body:"test"})).status,405);
  assert.throws(()=>buildWorker("main"));
});
