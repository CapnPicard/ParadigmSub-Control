"""Discovery and setup without manually entering a Bluetooth address."""

from typing import Any

import voluptuous as vol
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .client import DeviceError, SubwooferClient
from .const import CONF_MODEL, DOMAIN
from .profiles import PROFILES, identify


class ParadigmConfigFlow(ConfigFlow, domain=DOMAIN):
    """Offer discovered subwoofers and validate the selected unit."""

    VERSION = 1

    def __init__(self) -> None:
        super().__init__()
        self._devices: dict[str, tuple[str, str]] = {}
        self._discovered: tuple[str, str, str] | None = None

    async def async_step_bluetooth(
        self, discovery_info: bluetooth.BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle automatic discovery without opening a BLE connection yet."""
        model = identify(discovery_info.name)
        if model is None:
            return self.async_abort(reason="unsupported_device")
        address = discovery_info.address.upper()
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        self._discovered = (address, *model)
        self.context["title_placeholders"] = {"name": model[1]}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm a discovered device, then check it with a volume read."""
        assert self._discovered is not None
        address, model, name = self._discovered
        errors: dict[str, str] = {}
        if user_input is not None:
            if result := await self._async_try_setup(address, model, name):
                return result
            errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": name},
            errors=errors,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """List nearby subwoofers under Add integration."""
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            model, name = self._devices[address]
            await self.async_set_unique_id(address, raise_on_progress=False)
            if result := await self._async_try_setup(address, model, name):
                return result
            errors["base"] = "cannot_connect"

        configured = self._async_current_ids()
        self._devices = {
            info.address.upper(): model
            for info in bluetooth.async_discovered_service_info(
                self.hass, connectable=True
            )
            if info.address.upper() not in configured and (model := identify(info.name))
        }
        if not self._devices and not errors:
            return self.async_abort(reason="no_devices_found")
        if not self._devices:
            return self.async_abort(reason="cannot_connect")

        options = [
            SelectOptionDict(value=address, label=f"{name} · {address[-5:]}")
            for address, (_, name) in sorted(
                self._devices.items(), key=lambda item: (item[1][1], item[0])
            )
        ]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            errors=errors,
        )

    async def _async_try_setup(
        self, address: str, model: str, name: str
    ) -> ConfigFlowResult | None:
        """Validate one selected caisson and prevent duplicate entries."""
        self._abort_if_unique_id_configured()
        try:
            await SubwooferClient(self.hass, address, PROFILES[model]).probe()
        except DeviceError:
            return None
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=name, data={CONF_ADDRESS: address, CONF_MODEL: model}
        )
