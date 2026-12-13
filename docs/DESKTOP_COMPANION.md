# RunAtlas Desktop Companion — experimental source preview

The companion is a small optional Python/Tk desktop utility. It is not a packaged or signed installer, not the full local web application, and not a benchmark runner. It does not start a local server or contact Cloudflare.

## Run from source

Install Git, Python 3.12+, uv, and the Tk support appropriate to your operating system. From a reviewed checkout:

```sh
uv sync --frozen --package lahl-simulation --no-dev
uv run --no-sync python -m lahl_simulation.desktop
```

Use Scan my hardware, review the consent prompt and result, then Save profile to a new JSON file. The utility does not overwrite existing files. Optional Linux graphics discovery returns vendor categories and AMD driver-reported total VRAM if available. Windows additionally reads the CPU model and, only if graphics is selected, PCI display-class driver registry entries (vendor and model label). Entries may be stale and are not an active-device inventory. Windows VRAM and macOS graphics remain unknown; OS and CPU architecture and total RAM are coarse OS reports, not independently verified.

CLI-only alternative (no GUI dependency):

```sh
uv run --no-sync python -m lahl_simulation discover --consent
```

Copy the JSON output into a new file if desired. Add --graphics only if wanted.

## Transfer to RunAtlas Web

Open the Web preview and use Bring your hardware profile to select a discovery JSON or the existing reduced Hardware Passport JSON. The file is read locally, bounded to 64 KiB, validated against closed formats and displayed using plain text. No upload or persistence. Imported passport summaries are read-only. Hardware totals do not establish usable capacities. For a discovery report, enter reviewed usable RAM and dedicated VRAM manually (or leave unknown) and explicitly apply to Computer A. Shared memory is not modeled. Clear removes the displayed report but does not undo previously applied calculator values.

## Validation limits

The profile writer and parser have automated checks; actual GUI interaction on physical Windows/Linux/macOS machines and signed distributables remain outstanding. No hardware certification, runtime compatibility, or measured performance is implied.

## Standalone Python wheel preview

The Desktop preview distribution workflow builds the simulation wheel, verifies import from an isolated installed environment, exercises the desktop window on an isolated Linux display with synthetic discovery, and attaches the wheel, license and instructions as an Actions artifact after successful checks. This is a test distribution, not an EXE/MSI or a signed installer. Download the artifact from the successful workflow run for the intended revision. With a trusted Python 3.12+ and Tk installation, install the wheel in a dedicated virtual environment and run `python -m lahl_simulation.desktop`. Dependency installation requires Internet access unless the required packages are already available locally. No Docker or database is required. Native Windows and macOS GUI validation remains pending.

## Windows x64 portable executable preview

The Windows desktop executable preview workflow packages the companion with PyInstaller 6.22.3 in a disposable Windows x64 build environment. It creates a portable directory containing RunAtlas-Desktop.exe and its runtime files, not a single-file installer. After a successful run, the Actions artifact includes the complete directory, build dependency inventory, Git revision and file SHA-256 hashes. Keep the directory intact after extraction. The packaged synthetic self-test opens and closes Tk and checks a synthetic profile round trip; a separate native Tk test exercises consent and local export using mocked discovery. Neither test scans real hardware. This is an unsigned developer-test artifact, not a production release. Packaging dependencies are not fully locked, third-party redistribution notices and signing still require review. Do not disable Windows security checks or bypass security warnings. For general use prefer the reviewed source/wheel path until the packaged release is approved.

The updated browser accepts both the original profile and the extended optional CPU/GPU model fields. Windows registry driver labels and total RAM are only reported metadata; no device identifiers, registry paths, driver versions, serial numbers or usable-memory claims are exported. Review the local file before sharing. No subprocesses or network requests are introduced.
