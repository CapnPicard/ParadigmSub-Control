"""Refresh and confirm settings without retaining a Bluetooth connection."""

import asyncio
import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import DeviceError, DeviceState, SubwooferClient
from .const import (
    CONF_REFRESH_INTERVAL_MINUTES,
    DEFAULT_REFRESH_INTERVAL_MINUTES,
    DOMAIN,
)
from .profiles import Setting

_LOGGER = logging.getLogger(__name__)
RELATED_SETTINGS = {
    "listening_mode": frozenset(
        {
            "volume",
            "arc",
            "deep_bass",
            "phase",
            "polarity",
            "low_pass_enabled",
            "low_pass_frequency",
            "low_pass_order",
        }
    ),
    "low_pass_enabled": frozenset({"low_pass_order", "low_pass_frequency"}),
    "low_pass_order": frozenset({"low_pass_enabled", "low_pass_frequency"}),
    "sweep_mode": frozenset({"sweep_frequency"}),
}


class SubwooferCoordinator(DataUpdateCoordinator[DeviceState]):
    """Maintain the latest values received from the subwoofer."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: SubwooferClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=timedelta(
                minutes=entry.options.get(
                    CONF_REFRESH_INTERVAL_MINUTES, DEFAULT_REFRESH_INTERVAL_MINUTES
                )
            ),
            always_update=False,
        )
        self.client = client
        self._operation_lock = asyncio.Lock()

    async def _async_update_data(self) -> DeviceState:
        async with self._operation_lock:
            try:
                return await self.client.read_state(self.data)
            except DeviceError as err:
                raise UpdateFailed(str(err)) from err

    async def async_set_setting(self, setting: Setting, value: int) -> None:
        """Update one setting, then reflect the verified response in HA."""
        async with self._operation_lock:
            related = tuple(
                item
                for item in self.client.profile.settings
                if item.key in RELATED_SETTINGS.get(setting.key, ())
                and item.key in self.data.values
            )
            try:
                values = await self.client.write_setting(setting, value, related)
            except DeviceError as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="command_failed",
                ) from err

            merged = self.data.values.copy()
            for item in related:
                merged.pop(item.key, None)
            merged.update(values)
            self.async_set_updated_data(DeviceState(merged, self.data.firmware))
            if values[setting.key] != value:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="value_not_confirmed",
                )


ParadigmConfigEntry = ConfigEntry[SubwooferCoordinator]
