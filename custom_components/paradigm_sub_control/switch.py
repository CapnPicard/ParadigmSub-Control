"""Toggle settings for the subwoofer."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ParadigmConfigEntry
from .entity import SubwooferEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ParadigmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add ARC and low-pass filter toggles."""
    coordinator = entry.runtime_data
    async_add_entities(
        SubwooferSwitch(coordinator, setting)
        for setting in coordinator.client.profile.settings
        if setting.kind == "switch"
    )


class SubwooferSwitch(SubwooferEntity, SwitchEntity):
    """One on/off control."""

    @property
    def is_on(self) -> bool | None:
        value = self.value
        return bool(value) if value is not None else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self.setting, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self.setting, 0)
