// Test-only static server, never exposed publicly. Mirrors static response headers.
import { createServer } from "node:http";
import { readFileSync } from "node:fs";
const root = new URL("../public/", import.meta.url);
const headers = Object.fromEntries(readFileSync(new URL("_headers",root),"utf8").split("\n").filter(x => x.startsWith("  ")).map(x => {const i=x.indexOf(":");return [x.slice(0,i).trim(),x.slice(i+1).trim()];}));
const files = {"/":"index.html","/style.css":"style.css","/app.mjs":"app.mjs","/engine.mjs":"engine.mjs"};
createServer((req,res)=>{
  const name=files[req.url];
  if(req.method!=="GET" || typeof name!=="string" || !Object.hasOwn(files,req.url)){res.writeHead(404,headers);res.end();return;}
  const type=name.endsWith(".html")?"text/html":name.endsWith(".css")?"text/css":"text/javascript";
  res.writeHead(200,{...headers,"Content-Type":type+"; charset=utf-8"});
  res.end(readFileSync(new URL(name,root)));
}).listen(4173,"127.0.0.1");
