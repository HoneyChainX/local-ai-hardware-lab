# RunAtlas AI public Web preview — Cloudflare

The current full application is local web software (Next.js, Python/FastAPI, PostgreSQL). It is not a native desktop installer and is not safe to expose as-is. The separate public Web preview in `apps/public-web/public` contains static HTML, CSS and browser modules; it does not proxy or expose the local API, accept accounts, store data, or run benchmarks. The host still handles ordinary HTTP access metadata.

## Scope

The public preview implements a subset of the analytical memory method: full-attention KV with unpadded or pinned llama.cpp v0.8.0 padding assumptions; independent RAM and dedicated VRAM budgets with explicit combined overhead ranges; two declared computer profiles; reduced local JSON summary; caller-supplied approximate energy/cost; short literacy lessons. Synthetic defaults are labeled. No runtime compatibility decision, live hardware detection, measured performance, shared-memory modeling, or public benchmark dataset. Use the full [local application](LOCAL_BETA.md) for the existing Python tools. Do not interpret the public preview as feature parity.

## Recommended deployment: Workers Static Assets

After the public Web PR passes and is merged, connect this GitHub repository in the [Cloudflare dashboard](https://dash.cloudflare.com/). Select Workers & Pages, Create application, import the existing Git repository (Workers Builds). Use:

- Worker name: `runatlas-ai` (or another available name).
- Repository: `HoneyChainX/runatlas-ai`.
- Production branch: `main`.
- Root directory: `apps/public-web`.
- Build command: blank (no build).
- Deploy command: `npx wrangler deploy`.
- No environment variables, database bindings, API keys, or paid services are required by the application itself.

The included Wrangler configuration uploads only the `public` directory and uses static assets; no worker code or API is needed. The `_headers` file restricts browser network connections and embedding. Check the deployment and its actual assigned workers.dev URL in the dashboard. Do not assert a live URL until verified. Review Cloudflare account terms, access and plan before deployment.

For a Pages project instead, import the repository, choose no framework, root directory `apps/public-web`, build command blank (or `exit 0`), output directory `public`. Do not connect the full local application or expose it using a tunnel.

Official docs: [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/), [Workers Builds configuration](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/), [Pages Git integration](https://developers.cloudflare.com/pages/get-started/git-integration/).

## Acceptance

Run `node --test apps/public-web/tests/engine.test.mjs` from the root. Serve only the public directory on localhost for browser testing. Verify desktop/mobile, initial synthetic labels, both computer results, missing capacity, invalid ranges, stale results, local download, cost form, and security response headers on the deployed domain. No actual device scan or external API requests should occur. Record the deployed URL and commit once verified.


## Deployment record

Cloudflare API confirmed Worker `runatlas-ai`, deployment `e22532acc9c74f4089777ac86dd4b907`, source commit `00ccd0e064d624816efc909150f12a5c8685875f`, on 2026-12-12. Assigned URL: https://runatlas-ai.smartcody94.workers.dev/. The current deployment uses a small module serving the checked-in HTML/CSS/JS as embedded static response bodies with a fixed allowlist and the same security headers. This was an API upload, not Workers Builds or Wrangler Static Assets; GitHub automatic deployment is not configured. Independent external HTTP verification was unavailable. The separate static-assets configuration remains the preferred long-term path.

The desktop/Web bridge is in development: local profile and reduced workload passport files are read only in the browser, with closed schema validation. Discovery totals never populate usable capacity automatically. Review and enter capacities explicitly.

### Desktop bridge update

Cloudflare confirmed API deployment `cdac26f0f54b4b9d8c97ae4eeef3456b` from merged commit `65830775cf16a4f92198031980ec48f714186c1f`. The tested PR and merged Git trees are identical. The public URL remains https://runatlas-ai.smartcody94.workers.dev/. Independent external HTTP verification is unavailable. The import feature is now included in the deployed module.

The reproducible module builder is `node apps/public-web/scripts/build-worker.mjs FULL_GIT_SHA OUTPUT.mjs`, using only the exact four public assets and security headers. The test suite exercises the same routing and response contract. GitHub CI produces a downloadable module artifact, not an automatic deployment. Workers Builds or credentialed deployment remains a separate setup step. No account secrets should enter the repository.

## Workspace redesign

Responsive navigation, live analysis status, browser-only theme switching, synthetic model/workload presets, structured resource cards and ownership cost summaries. Presets do not represent actual named model measurements. All original form fields, explicit import consent and download behavior remain. The display is not a speed or compatibility assessment. No extra assets, network requests, cookies or browser persistence.
