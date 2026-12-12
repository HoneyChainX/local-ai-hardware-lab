# RunAtlas Desktop Companion — experimental source preview

The companion is a small optional Python/Tk desktop utility. It is not a packaged or signed installer, not the full local web application, and not a benchmark runner. It does not start a local server or contact Cloudflare.

## Run from source

Install Git, Python 3.12+, uv, and the Tk support appropriate to your operating system. From a reviewed checkout:

```sh
uv sync --frozen --package lahl-simulation --no-dev
uv run --no-sync python -m lahl_simulation.desktop
```

Use Scan my hardware, review the consent prompt and result, then Save profile to a new JSON file. The utility does not overwrite existing files. Optional Linux graphics discovery returns vendor categories and AMD driver-reported total VRAM if available. Windows/macOS graphics remain unknown; OS and CPU architecture and total RAM are coarse OS reports, not independently verified.

CLI-only alternative (no GUI dependency):

```sh
uv run --no-sync python -m lahl_simulation discover --consent
```

Copy the JSON output into a new file if desired. Add --graphics only if wanted.

## Transfer to RunAtlas Web

Open the Web preview and use Bring your hardware profile to select a discovery JSON or the existing reduced Hardware Passport JSON. The file is read locally, bounded to 64 KiB, validated against closed formats and displayed using plain text. No upload or persistence. Imported passport summaries are read-only. Hardware totals do not establish usable capacities. For a discovery report, enter reviewed usable RAM and dedicated VRAM manually (or leave unknown) and explicitly apply to Computer A. Shared memory is not modeled. Clear removes the displayed report but does not undo previously applied calculator values.

## Validation limits

The profile writer and parser have automated checks; actual GUI interaction on physical Windows/Linux/macOS machines and signed distributables remain outstanding. No hardware certification, runtime compatibility, or measured performance is implied.
