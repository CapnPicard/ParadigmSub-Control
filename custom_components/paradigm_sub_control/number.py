"""Numeric settings for the subwoofer."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ParadigmConfigEntry, SubwooferCoordinator
from .entity import SubwooferEntity
from .profiles import Setting


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ParadigmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add volume, phase, frequency and bass controls."""
    coordinator = entry.runtime_data
    async_add_entities(
        SubwooferNumber(coordinator, setting)
        for setting in coordinator.client.profile.settings
        if setting.kind == "number"
    )


class SubwooferNumber(SubwooferEntity, NumberEntity):
    """One numerical control."""

    _attr_mode = NumberMode.SLIDER
    _attr_native_step = 1

    def __init__(self, coordinator: SubwooferCoordinator, setting: Setting) -> None:
        super().__init__(coordinator, setting)
        self._attr_native_min_value = setting.minimum
        self._attr_native_max_value = setting.maximum
        self._attr_native_unit_of_measurement = setting.unit

    @property
    def native_value(self) -> int | None:
        return self.value

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_setting(self.setting, round(value))
