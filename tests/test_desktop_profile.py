import pytest

from lahl_simulation.desktop import save_profile
from lahl_simulation.discovery import HardwareDiscovery


def test_save_profile_is_closed_and_does_not_overwrite(tmp_path):
    profile = HardwareDiscovery(
        os="linux",
        cpu_architecture="x86_64",
        os_reported_total_ram_bytes=32 * 2**30,
    )
    path = tmp_path / "profile.json"
    save_profile(path, profile)
    assert HardwareDiscovery.model_validate_json(path.read_bytes()) == profile
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        save_profile(path, profile)
    assert path.read_bytes() == original
