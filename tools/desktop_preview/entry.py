"""Native executable entry point; synthetic self-test never discovers hardware."""

import sys
import tempfile
import tkinter as tk
from pathlib import Path

from lahl_simulation.desktop import main, save_profile
from lahl_simulation.discovery import HardwareDiscovery


def self_test():
    root = tk.Tk()
    root.withdraw()
    try:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.json"
            sample = HardwareDiscovery(
                os="windows", cpu_architecture="x86_64", os_reported_total_ram_bytes=32 * 2**30
            )
            save_profile(path, sample)
            if HardwareDiscovery.model_validate_json(path.read_bytes()) != sample:
                raise RuntimeError("Synthetic profile round-trip failed")
        root.update_idletasks()
    finally:
        root.destroy()


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit(2)
