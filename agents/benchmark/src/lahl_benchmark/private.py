"""In-memory inputs. These objects must never be passed to a report serializer."""

import hashlib
import json
import math
from dataclasses import dataclass, field

from lahl_benchmark_schema import RunSettings


def _local_path(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 4096
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
        or "://" in value
        or value.startswith(("//", "\\\\"))
    ):
        raise ValueError("invalid_local_path")
    return value


@dataclass(frozen=True, slots=True)
class Limits:
    startup_seconds: float = 120
    request_seconds: float = 180
    session_seconds: float = 900
    shutdown_seconds: float = 5
    approval_seconds: float = 300

    def __post_init__(self):
        for name in self.__slots__:
            value = getattr(self, name)
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 3600:
                raise ValueError("invalid_time_budget")


@dataclass(frozen=True, slots=True, repr=False)
class PrivateRunSpec:
    executable: str
    model: str
    settings: RunSettings = field(default_factory=RunSettings)
    limits: Limits = field(default_factory=Limits)
    device_locator: str | None = None

    def __post_init__(self):
        _local_path(self.executable)
        _local_path(self.model)
        if not isinstance(self.settings, RunSettings) or not isinstance(self.limits, Limits):
            raise ValueError("invalid_private_plan")
        # Revalidate even a caller's model_construct/model_copy result.
        object.__setattr__(self, "settings", RunSettings.model_validate(self.settings))
        if self.device_locator is not None and (
            not isinstance(self.device_locator, str)
            or not 1 <= len(self.device_locator) <= 256
            or any(ord(c) < 32 for c in self.device_locator)
        ):
            raise ValueError("invalid_private_device")

    def __repr__(self):
        return "PrivateRunSpec(<private>)"

    def _approval_digest(self) -> bytes:
        # This digest is an ephemeral consent binding, NEVER an exported identity.
        data = [
            self.executable,
            self.model,
            self.device_locator,
            self.settings.model_dump(mode="json"),
            [getattr(self.limits, name) for name in self.limits.__slots__],
        ]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).digest()
