import json

from lahl_simulation.__main__ import main
from lahl_simulation.discovery import _linux_graphics, discover_hardware


def _device(root, card, vendor, total=None):
    path = root / card / "device"
    path.mkdir(parents=True)
    (path / "vendor").write_text(vendor)
    if total is not None:
        (path / "mem_info_vram_total").write_text(total)


def test_linux_graphics_only_coarse_fields(tmp_path):
    _device(tmp_path, "card0", "0x10de")
    _device(tmp_path, "card1", "0x1002", str(8 * 2**30))
    _device(tmp_path, "card2", "0x8086")
    _device(tmp_path, "card3", "0x1002", "invalid")
    _device(tmp_path, "card0-HDMI-A-1", "0x10de")
    result = _linux_graphics(tmp_path)
    assert [item.vendor for item in result] == ["nvidia", "amd", "intel", "amd"]
    assert result[1].reported_vram_total_bytes == 8 * 2**30
    assert result[0].reported_vram_total_bytes is None
    assert result[3].reported_vram_total_bytes is None
    assert "card1" not in result[1].model_dump_json()


def test_discovery_graphics_explicit(monkeypatch, tmp_path, capsys):
    _device(tmp_path, "card0", "0x1002", str(8 * 2**30))
    monkeypatch.setattr("platform.system", lambda: "Linux")
    monkeypatch.setattr(
        "lahl_simulation.discovery._linux_graphics", lambda: _linux_graphics(tmp_path)
    )
    assert discover_hardware(consent=True).graphics_status == "not_requested"
    assert main(["discover", "--consent", "--graphics"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["graphics_status"] == "partial"
    assert result["graphics_devices"][0]["vendor"] == "amd"
    assert result["usable_vram_bytes"] is None


def test_non_linux_graphics_unknown(monkeypatch):
    monkeypatch.setattr("platform.system", lambda: "Darwin")
    result = discover_hardware(consent=True, include_graphics=True)
    assert result.graphics_status == "unavailable"
    assert result.graphics_devices == ()
