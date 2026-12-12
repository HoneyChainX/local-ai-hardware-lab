"""Local, coarse OS-reported hardware metadata; no subprocesses or network."""

import ctypes
import os
import platform
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from .schemas import ByteCount, Schema


ModelName = Annotated[
    str, Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9][A-Za-z0-9 ._()+,@/-]*$")
]


class GraphicsDevice(Schema):
    vendor: Literal["nvidia", "amd", "intel", "other"]
    reported_vram_total_bytes: ByteCount | None = None
    model: ModelName | None = None
    evidence: Literal["linux_sysfs_unverified", "windows_registry_unverified"] = (
        "linux_sysfs_unverified"
    )


class HardwareDiscovery(Schema):
    os: str | None
    cpu_architecture: str | None
    cpu_model: ModelName | None = None
    os_reported_total_ram_bytes: ByteCount | None
    usable_ram_bytes: ByteCount | None = None
    usable_vram_bytes: ByteCount | None = None
    graphics_devices: tuple[GraphicsDevice, ...] = ()
    graphics_status: Literal["not_requested", "unavailable", "partial"] = "not_requested"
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


def _read_small(path: Path) -> str | None:
    try:
        with path.open("r", encoding="ascii") as handle:
            value = handle.read(65)
        return value.strip() if len(value) <= 64 else None
    except (OSError, UnicodeError):
        return None


def _linux_graphics(root: Path = Path("/sys/class/drm")) -> tuple[GraphicsDevice, ...]:
    """Read coarse vendor IDs and AMD driver totals only; never expose device paths."""
    vendors = {"0x10de": "nvidia", "0x1002": "amd", "0x8086": "intel"}
    devices = []
    try:
        cards = sorted(root.iterdir(), key=lambda path: path.name)
    except OSError:
        return ()
    for card in cards:
        if not re.fullmatch(r"card[0-9]+", card.name):
            continue
        device = card / "device"
        vendor_id = _read_small(device / "vendor")
        if vendor_id is None or not re.fullmatch(r"0x[0-9a-f]{4}", vendor_id):
            continue
        vendor = vendors.get(vendor_id, "other")
        total = None
        if vendor == "amd":
            raw = _read_small(device / "mem_info_vram_total")
            if raw is not None and re.fullmatch(r"[0-9]{1,16}", raw):
                value = int(raw)
                if 0 < value <= 2**50:
                    total = value
        devices.append(GraphicsDevice(vendor=vendor, reported_vram_total_bytes=total))
        if len(devices) == 16:
            break
    return tuple(devices)


def _model_name(value: object) -> str | None:
    if not isinstance(value, str) or len(value) > 256:
        return None
    name = " ".join(value.replace("®", "").replace("™", "").split())
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()+,@/-]{0,119}", name):
        return name
    return None


def _windows_inventory(include_graphics: bool):
    """Read only coarse CPU model and display-class driver entries, not active devices."""
    try:
        import winreg
    except ImportError:
        return None, ()
    cpu = None
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
        ) as key:
            cpu = _model_name(winreg.QueryValueEx(key, "ProcessorNameString")[0])
    except OSError:
        pass
    if not include_graphics:
        return cpu, ()
    vendors = {"10de": "nvidia", "1002": "amd", "8086": "intel"}
    devices = []
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}",
        ) as parent:
            for index in range(64):
                try:
                    child = winreg.EnumKey(parent, index)
                except OSError:
                    break
                if not re.fullmatch(r"[0-9]{4}", child):
                    continue
                try:
                    with winreg.OpenKey(parent, child) as key:
                        raw = winreg.QueryValueEx(key, "MatchingDeviceId")[0]
                        if not isinstance(raw, str) or len(raw) > 512:
                            continue
                        match = re.match(r"pci\\ven_([0-9a-f]{4})&", raw.lower())
                        if not match:
                            continue
                        vendor = vendors.get(match.group(1), "other")
                        try:
                            model = _model_name(winreg.QueryValueEx(key, "DriverDesc")[0])
                        except OSError:
                            model = None
                        devices.append(
                            GraphicsDevice(
                                vendor=vendor,
                                model=model,
                                evidence="windows_registry_unverified",
                            )
                        )
                except OSError:
                    continue
                if len(devices) == 16:
                    break
    except OSError:
        pass
    return cpu, tuple(devices)


def discover_hardware(
    *, consent: bool = False, include_graphics: bool = False
) -> HardwareDiscovery:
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
    cpu_model = None
    graphics = ()
    if system == "windows":
        cpu_model, graphics = _windows_inventory(include_graphics is True)
    elif include_graphics is True and system == "linux":
        graphics = _linux_graphics()
    graphics_status = "not_requested"
    if include_graphics is True:
        graphics_status = "partial" if graphics else "unavailable"
    return HardwareDiscovery(
        os=system if system in {"windows", "linux", "darwin"} else None,
        cpu_architecture=architecture,
        cpu_model=cpu_model,
        os_reported_total_ram_bytes=_total_ram(system),
        graphics_devices=graphics,
        graphics_status=graphics_status,
    )
