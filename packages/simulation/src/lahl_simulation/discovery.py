"""Local, coarse OS-reported hardware metadata; no subprocesses or network."""

import ctypes
import os
import platform

from .schemas import ByteCount, Schema


class HardwareDiscovery(Schema):
    os: str | None
    cpu_architecture: str | None
    os_reported_total_ram_bytes: ByteCount | None
    usable_ram_bytes: ByteCount | None = None
    usable_vram_bytes: ByteCount | None = None
    evidence: str = "local_os_reported_unverified"


def _windows_ram() -> int | None:
    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            ("total_phys", ctypes.c_ulonglong),
            ("avail_phys", ctypes.c_ulonglong),
            ("total_page", ctypes.c_ulonglong),
            ("avail_page", ctypes.c_ulonglong),
            ("total_virtual", ctypes.c_ulonglong),
            ("avail_virtual", ctypes.c_ulonglong),
            ("avail_extended", ctypes.c_ulonglong),
        ]

    state = MemoryStatus()
    state.length = ctypes.sizeof(state)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
        return state.total_phys
    return None


def _total_ram(system: str) -> int | None:
    try:
        if system == "windows":
            value = _windows_ram()
        elif system in {"linux", "darwin"}:
            pages = os.sysconf("SC_PHYS_PAGES")
            size = os.sysconf("SC_PAGE_SIZE")
            value = pages * size if pages > 0 and size > 0 else None
        else:
            return None
    except (AttributeError, OSError, ValueError):
        return None
    return value if value is not None and 0 < value <= 2**50 else None


def discover_hardware(*, consent: bool = False) -> HardwareDiscovery:
    """Return only coarse OS, CPU architecture and total physical RAM when available."""
    if consent is not True:
        raise ValueError("explicit hardware discovery consent required")
    system = platform.system().lower()
    machine = platform.machine().lower()
    architecture = {
        "amd64": "x86_64",
        "x86_64": "x86_64",
        "arm64": "aarch64",
        "aarch64": "aarch64",
        "i386": "x86",
        "i686": "x86",
    }.get(machine)
    return HardwareDiscovery(
        os=system if system in {"windows", "linux", "darwin"} else None,
        cpu_architecture=architecture,
        os_reported_total_ram_bytes=_total_ram(system),
    )
