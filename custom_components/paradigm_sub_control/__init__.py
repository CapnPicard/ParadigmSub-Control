"""Home Assistant integration for Paradigm Bluetooth subwoofers."""

from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant

from .client import SubwooferClient
from .const import CONF_MODEL, CONF_PREFERRED_ADAPTER, PLATFORMS
from .coordinator import ParadigmConfigEntry, SubwooferCoordinator
from .profiles import PROFILES


async def async_setup_entry(hass: HomeAssistant, entry: ParadigmConfigEntry) -> None:
    """Start reading the subwoofer and set up its entities."""
    profile = PROFILES[entry.data[CONF_MODEL]]
    client = SubwooferClient(
        hass,
        entry.data[CONF_ADDRESS],
        profile,
        entry.options.get(CONF_PREFERRED_ADAPTER),
        config_entry_id=entry.entry_id,
    )
    coordinator = SubwooferCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass: HomeAssistant, entry: ParadigmConfigEntry) -> None:
    """Unload the device's entities."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
