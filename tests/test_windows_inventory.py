import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from lahl_simulation.discovery import _model_name, _windows_inventory, discover_hardware


def test_registry_reads_only_coarse_fields(monkeypatch):
    reads = []

    def open_key(parent, child):
        return nullcontext(child)

    def enum_key(parent, index):
        if index == 0:
            return "0000"
        raise OSError

    def query(key, value):
        reads.append(value)
        data = {
            "ProcessorNameString": "Intel(R) Core(TM) i7",
            "MatchingDeviceId": r"PCI\VEN_10DE&DEV_1234",
            "DriverDesc": "NVIDIA GeForce RTX 4070",
        }
        return data[value], 1

    fake = SimpleNamespace(
        HKEY_LOCAL_MACHINE=0, OpenKey=open_key, EnumKey=enum_key, QueryValueEx=query
    )
    monkeypatch.setitem(sys.modules, "winreg", fake)
    monkeypatch.setattr("platform.system", lambda: "Windows")
    monkeypatch.setattr("platform.machine", lambda: "AMD64")
    monkeypatch.setattr("lahl_simulation.discovery._total_ram", lambda _: 32 * 2**30)
    with pytest.raises(ValueError):
        discover_hardware()
    assert reads == []
    cpu, devices = _windows_inventory(False)
    assert cpu == "Intel(R) Core(TM) i7"
    assert devices == ()
    assert reads == ["ProcessorNameString"]
    profile = discover_hardware(consent=True, include_graphics=True)
    assert profile.graphics_devices[0].vendor == "nvidia"
    assert profile.graphics_devices[0].model == "NVIDIA GeForce RTX 4070"
    assert profile.graphics_devices[0].reported_vram_total_bytes is None
    assert profile.usable_vram_bytes is None
    assert "DEV_1234" not in profile.model_dump_json()
    assert set(reads) == {"ProcessorNameString", "MatchingDeviceId", "DriverDesc"}


def test_invalid_model_names_not_exported():
    assert _model_name("<script>") is None
    assert _model_name("A" * 121) is None
    assert _model_name("Intel® Core™") == "Intel Core"
