"""Optional local desktop discovery companion; no network, service or automatic scan."""

from pathlib import Path

from .discovery import HardwareDiscovery, discover_hardware


def save_profile(path: Path, profile: HardwareDiscovery) -> None:
    """Save only a validated coarse profile; never overwrite an existing file."""
    with path.open("x", encoding="utf-8") as stream:
        stream.write(profile.model_dump_json(indent=2) + "\n")


def main() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("RunAtlas AI — Local Hardware Companion (preview)")
    root.geometry("720x620")
    root.minsize(480, 420)
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Know your machine. Know your AI.").pack(anchor="w")
    ttk.Label(
        frame,
        text=(
            "Scan only when requested. OS-reported totals are not usable memory. "
            "No identifiers, network requests or benchmark runs."
        ),
        wraplength=430,
    ).pack(anchor="w", pady=(8, 12))
    graphics = tk.BooleanVar(value=False)
    ttk.Checkbutton(
        frame, text="Include coarse graphics discovery (Linux only)", variable=graphics
    ).pack(anchor="w")
    result = tk.Text(frame, height=16, wrap="word", state="disabled")
    profile = None
    status = tk.StringVar(value="No scan performed.")

    def show(value: str) -> None:
        result.configure(state="normal")
        result.delete("1.0", "end")
        result.insert("1.0", value)
        result.configure(state="disabled")

    def clear() -> None:
        nonlocal profile
        profile = None
        save.configure(state="disabled")
        show("")
        status.set("No current profile.")

    def scan() -> None:
        nonlocal profile
        clear()
        if not messagebox.askyesno(
            "Hardware discovery consent",
            "Read coarse local hardware metadata? Nothing is uploaded.",
            parent=root,
        ):
            return
        try:
            profile = discover_hardware(consent=True, include_graphics=graphics.get())
            show(profile.model_dump_json(indent=2))
            status.set("OS-reported and unverified. Review before saving.")
            save.configure(state="normal")
        except (OSError, ValueError):
            clear()
            status.set("Discovery unavailable.")

    def export() -> None:
        if profile is None:
            return
        path = filedialog.asksaveasfilename(
            parent=root,
            initialfile="runatlas-hardware-profile.json",
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
        )
        if not path:
            return
        try:
            save_profile(Path(path), profile)
            status.set("Profile saved locally. Import it manually in RunAtlas Web.")
        except OSError:
            status.set("Could not create file. Choose a new writable filename.")

    buttons = ttk.Frame(frame)
    buttons.pack(fill="x", pady=12)
    ttk.Button(buttons, text="Scan my hardware", command=scan).pack(side="left")
    save = ttk.Button(buttons, text="Save profile", command=export, state="disabled")
    save.pack(side="left", padx=8)
    ttk.Button(buttons, text="Clear", command=clear).pack(side="left")
    ttk.Label(frame, textvariable=status, wraplength=430).pack(anchor="w", pady=(0, 8))
    result.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
