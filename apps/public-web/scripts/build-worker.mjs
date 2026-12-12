import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { pathToFileURL } from "node:url";

const expected = ["_headers","app.mjs","engine.mjs","index.html","style.css"];

export function buildWorker(revision, root = new URL("../public/", import.meta.url)) {
  if (!/^[0-9a-f]{40}$/.test(revision)) throw new Error("Full Git commit SHA required");
  if (JSON.stringify(readdirSync(root).sort()) !== JSON.stringify(expected)) {
    throw new Error("Unexpected public asset set");
  }
  const read = name => readFileSync(new URL(name, root), "utf8");
  const security = Object.fromEntries(read("_headers").split("\n").filter(x=>x.startsWith("  ")).map(x=>{
    const i=x.indexOf(":");
    if(i<2) throw new Error("Malformed header");
    return [x.slice(0,i).trim(),x.slice(i+1).trim()];
  }));
  if(!security["Content-Security-Policy"]?.includes("connect-src 'none'")) {
    throw new Error("Browser connection boundary missing");
  }
  const assets = {
    "/": ["text/html", read("index.html")],
    "/style.css": ["text/css", read("style.css")],
    "/app.mjs": ["text/javascript", read("app.mjs")],
    "/engine.mjs": ["text/javascript", read("engine.mjs")],
  };
  return `const assets=${JSON.stringify(assets)};\nconst security=${JSON.stringify(security)};\nexport default {fetch(request){const path=new URL(request.url).pathname;const h=new Headers(security);h.set("X-RunAtlas-Revision",${JSON.stringify(revision)});h.set("Cache-Control","no-cache");if(!["GET","HEAD"].includes(request.method)){h.set("Allow","GET, HEAD");return new Response("Method not allowed",{status:405,headers:h});}if(!Object.hasOwn(assets,path))return new Response(request.method==="HEAD"?null:"Not found",{status:404,headers:h});const [type,body]=assets[path];h.set("Content-Type",type+"; charset=utf-8");return new Response(request.method==="HEAD"?null:body,{headers:h});}};\n`;
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const [revision, destination] = process.argv.slice(2);
  if(!destination) throw new Error("Usage: node build-worker.mjs FULL_SHA OUTPUT");
  writeFileSync(destination,buildWorker(revision),{flag:"wx"});
}
