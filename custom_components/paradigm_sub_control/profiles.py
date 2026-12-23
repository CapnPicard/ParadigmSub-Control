"""Supported subwoofer models and their application settings."""

from dataclasses import dataclass
from typing import Literal

SettingKind = Literal["number", "select", "switch"]


@dataclass(frozen=True, slots=True)
class Setting:
    """A read/write property supported by a subwoofer profile."""

    key: str
    command: str
    kind: SettingKind
    minimum: int = 0
    maximum: int = 0
    unit: str | None = None
    choices: tuple[tuple[int, str], ...] = ()

    def accepts(self, value: int) -> bool:
        """Return whether the device value is defined for this setting."""
        if self.choices:
            return any(code == value for code, _ in self.choices)
        return self.minimum <= value <= self.maximum


@dataclass(frozen=True, slots=True)
class Profile:
    """Identification and capabilities for one model."""

    model: str
    settings: tuple[Setting, ...]
    manufacturer: str = "Paradigm"


V10 = Profile(
    model="Defiance V10",
    settings=(
        Setting("volume", "VOL", "number", -40, 12, "dB"),
        Setting(
            "listening_mode",
            "LMD",
            "select",
            choices=((0, "music"), (1, "movie"), (2, "night")),
        ),
        Setting(
            "sweep_mode",
            "TSS",
            "select",
            choices=((0, "off"), (1, "sweep"), (2, "hold")),
        ),
        Setting("sweep_frequency", "TSF", "number", 20, 120, "Hz"),
        Setting("arc", "ARCEN", "switch", 0, 1),
        Setting("phase", "PHA", "number", 0, 180, "°"),
        Setting("polarity", "POL", "select", choices=((0, "normal"), (1, "inverted"))),
        Setting("deep_bass", "LBS", "number", -10, 10, "dB"),
        Setting("low_pass_enabled", "LPS", "switch", 0, 1),
        Setting("low_pass_frequency", "LPF", "number", 35, 120, "Hz"),
        Setting(
            "low_pass_order", "LPO", "select", choices=((3, "third"), (4, "fourth"))
        ),
    ),
)

PROFILES = {"SW110": V10}


def identify(advertised_name: str) -> tuple[str, str] | None:
    """Return the model code and display name from a BLE advertisement."""
    model, _, name = advertised_name.strip("\x00 ").partition("|")
    profile = PROFILES.get(model)
    if profile is None:
        return None
    return model, name.strip("\x00 ") or profile.model
