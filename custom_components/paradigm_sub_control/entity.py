"""Entity common to the settings exposed by a subwoofer."""

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SubwooferCoordinator
from .profiles import Setting


class SubwooferEntity(CoordinatorEntity[SubwooferCoordinator]):
    """A named control associated with one physical subwoofer."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SubwooferCoordinator, setting: Setting) -> None:
        super().__init__(coordinator)
        self.setting = setting
        self._attr_translation_key = setting.key
        self._attr_unique_id = f"{coordinator.client.address}_{setting.key}"
        client = coordinator.client
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, client.address)},
            connections={(CONNECTION_BLUETOOTH, client.address)},
            name=coordinator.name,
            manufacturer=client.profile.manufacturer,
            model=client.profile.model,
            sw_version=coordinator.data.firmware,
        )

    @property
    def available(self) -> bool:
        """Report unavailable controls individually when a reply is missing."""
        return super().available and self.setting.key in self.coordinator.data.values

    @property
    def value(self) -> int | None:
        """Return the last verified wire value, if present."""
        return self.coordinator.data.values.get(self.setting.key)
