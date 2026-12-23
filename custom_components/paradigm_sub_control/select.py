"""Enumerated subwoofer settings."""

from homeassistant.components.select import SelectEntity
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
    """Add listening, sweep, polarity and low-pass order controls."""
    coordinator = entry.runtime_data
    async_add_entities(
        SubwooferSelect(coordinator, setting)
        for setting in coordinator.client.profile.settings
        if setting.kind == "select"
    )


class SubwooferSelect(SubwooferEntity, SelectEntity):
    """One control whose values are mapped to translated choices."""

    def __init__(self, coordinator: SubwooferCoordinator, setting: Setting) -> None:
        super().__init__(coordinator, setting)
        self._by_value = dict(setting.choices)
        self._by_option = {option: value for value, option in setting.choices}
        self._attr_options = list(self._by_option)

    @property
    def current_option(self) -> str | None:
        value = self.value
        return self._by_value.get(value) if value is not None else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_setting(self.setting, self._by_option[option])
