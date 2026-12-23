"""Describe the subwoofer's Bluetooth events for Home Assistant Activity."""

from collections.abc import Callable

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry

from .const import DOMAIN, EVENT_BLUETOOTH_ACTIVITY


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[Event], dict[str, str]]], None],
) -> None:
    """Register the device-level Bluetooth activity event."""
    registry = device_registry.async_get(hass)

    @callback
    def describe_event(event: Event) -> dict[str, str]:
        device = registry.async_get(event.data["device_id"])
        name = (device.name_by_user or device.name) if device else None
        return {"name": name or event.data["name"], "message": event.data["message"]}

    async_describe_event(DOMAIN, EVENT_BLUETOOTH_ACTIVITY, describe_event)
