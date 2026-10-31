import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import openapiTS, { astToString } from "openapi-typescript";

const schema = JSON.parse(
  execFileSync("uv", ["run", "python", "scripts/export_openapi.py"], {
    encoding: "utf8",
  }),
);
const output =
  "// Generated from FastAPI OpenAPI. Run npm run api:types.\n" +
  astToString(await openapiTS(schema));
const target = "apps/web/src/lib/api.generated.ts";
if (process.argv.includes("--check")) {
  if (readFileSync(target, "utf8") !== output) {
    console.error(
      "API types are stale. Run npm run api:types and commit the result.",
    );
    process.exit(1);
  }
  console.log("API types match FastAPI OpenAPI.");
} else {
  writeFileSync(target, output);
  console.log(`Generated ${target}`);
}
