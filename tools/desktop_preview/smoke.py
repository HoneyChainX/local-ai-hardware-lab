"""Headful Tk smoke on an isolated CI display, with synthetic discovery only."""

import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from lahl_simulation import desktop
from lahl_simulation.discovery import HardwareDiscovery


def widgets(root):
    for child in root.winfo_children():
        yield child
        yield from widgets(child)


def main():
    root = tk.Tk()
    sample = HardwareDiscovery(
        os="linux", cpu_architecture="x86_64", os_reported_total_ram_bytes=32 * 2**30
    )
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "profile.json"
        try:
            with (
                patch("tkinter.Tk", return_value=root),
                patch.object(root, "mainloop"),
                patch("tkinter.messagebox.askyesno", side_effect=[False, True]),
                patch("tkinter.filedialog.asksaveasfilename", return_value=str(target)),
                patch.object(desktop, "discover_hardware", return_value=sample) as discovery,
            ):
                desktop.main()
                root.update_idletasks()
                buttons = {
                    w.cget("text"): w for w in widgets(root) if isinstance(w, ttk.Button)
                }
                scan = buttons["Scan my hardware"]
                save = buttons["Save profile"]
                assert str(save.cget("state")) == "disabled"
                scan.invoke()
                discovery.assert_not_called()
                scan.invoke()
                discovery.assert_called_once_with(consent=True, include_graphics=False)
                assert str(save.cget("state")) == "normal"
                save.invoke()
                assert HardwareDiscovery.model_validate_json(target.read_bytes()) == sample
                buttons["Clear"].invoke()
                assert str(save.cget("state")) == "disabled"
        finally:
            root.destroy()


if __name__ == "__main__":
    main()
