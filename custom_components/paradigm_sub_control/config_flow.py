"""Discovery and setup without manually entering a Bluetooth address."""

from typing import Any

import voluptuous as vol
from homeassistant.components import bluetooth
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .client import DeviceError, SubwooferClient
from .const import (
    AUTOMATIC_ADAPTER,
    CONF_MODEL,
    CONF_PREFERRED_ADAPTER,
    CONF_REFRESH_INTERVAL_MINUTES,
    DEFAULT_REFRESH_INTERVAL_MINUTES,
    DOMAIN,
    MAX_REFRESH_INTERVAL_MINUTES,
)
from .profiles import PROFILES, identify


def adapter_choices(hass: HomeAssistant, address: str) -> dict[str, str]:
    """List the connectable scanners that can see this subwoofer."""
    return {
        item.scanner.source: item.scanner.name
        for item in bluetooth.async_scanner_devices_by_address(
            hass, address, connectable=True
        )
    }


def adapter_schema(choices: dict[str, str], preferred: str) -> vol.Schema:
    """Build a selector with Automatic and the available hardware names."""
    options = [SelectOptionDict(value=AUTOMATIC_ADAPTER, label="Automatic")]
    options.extend(
        SelectOptionDict(value=source, label=name)
        for source, name in sorted(choices.items(), key=lambda item: (item[1], item[0]))
    )
    return vol.Schema(
        {
            vol.Required(CONF_PREFERRED_ADAPTER, default=preferred): SelectSelector(
                SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
            )
        }
    )


class ParadigmConfigFlow(ConfigFlow, domain=DOMAIN):
    """Offer discovered subwoofers and validate the selected unit."""

    VERSION = 1

    def __init__(self) -> None:
        super().__init__()
        self._devices: dict[str, tuple[str, str]] = {}
        self._discovered: tuple[str, str, str] | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        """Allow changing the preferred adapter on an existing subwoofer."""
        return ParadigmOptionsFlow()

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
        preferred = AUTOMATIC_ADAPTER
        if user_input is not None:
            preferred = user_input.get(CONF_PREFERRED_ADAPTER, AUTOMATIC_ADAPTER)
            if result := await self._async_try_setup(address, model, name, preferred):
                return result
            errors["base"] = "cannot_connect"
        adapters = adapter_choices(self.hass, address)
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": name},
            data_schema=adapter_schema(
                adapters, preferred if preferred in adapters else AUTOMATIC_ADAPTER
            )
            if len(adapters) > 1
            else None,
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
            if len(adapter_choices(self.hass, address)) > 1:
                self._discovered = (address, model, name)
                return await self.async_step_confirm()
            if result := await self._async_try_setup(
                address, model, name, AUTOMATIC_ADAPTER
            ):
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
        self, address: str, model: str, name: str, preferred: str
    ) -> ConfigFlowResult | None:
        """Validate one selected caisson and prevent duplicate entries."""
        self._abort_if_unique_id_configured()
        try:
            await SubwooferClient(
                self.hass, address, PROFILES[model], preferred
            ).probe()
        except DeviceError:
            return None
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=name,
            data={CONF_ADDRESS: address, CONF_MODEL: model},
            options={CONF_PREFERRED_ADAPTER: preferred}
            if preferred != AUTOMATIC_ADAPTER
            else {},
        )


class ParadigmOptionsFlow(OptionsFlowWithReload):
    """Configure the Bluetooth adapter and refresh interval for this subwoofer."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Save device options and keep an unavailable adapter selectable."""
        errors = {}
        interval = self.config_entry.options.get(
            CONF_REFRESH_INTERVAL_MINUTES, DEFAULT_REFRESH_INTERVAL_MINUTES
        )
        if user_input is not None:
            interval = user_input[CONF_REFRESH_INTERVAL_MINUTES]
            if (
                DEFAULT_REFRESH_INTERVAL_MINUTES
                <= interval
                <= MAX_REFRESH_INTERVAL_MINUTES
            ):
                return self._save_options(user_input[CONF_PREFERRED_ADAPTER], interval)
            errors[CONF_REFRESH_INTERVAL_MINUTES] = "invalid_refresh_interval"
            interval = DEFAULT_REFRESH_INTERVAL_MINUTES

        preferred = self.config_entry.options.get(
            CONF_PREFERRED_ADAPTER, AUTOMATIC_ADAPTER
        )
        choices = adapter_choices(self.hass, self.config_entry.data[CONF_ADDRESS])
        if preferred != AUTOMATIC_ADAPTER and preferred not in choices:
            scanner = bluetooth.async_scanner_by_source(self.hass, preferred)
            name = scanner.name if scanner else preferred
            choices[preferred] = f"{name} (currently unavailable)"
        return self.async_show_form(
            step_id="init",
            errors=errors,
            data_schema=adapter_schema(choices, preferred).extend(
                {
                    vol.Required(
                        CONF_REFRESH_INTERVAL_MINUTES, default=interval
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=DEFAULT_REFRESH_INTERVAL_MINUTES,
                            max=MAX_REFRESH_INTERVAL_MINUTES,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="min",
                        )
                    ),
                }
            ),
        )

    def _save_options(self, preferred: str, interval: float) -> ConfigFlowResult:
        """Store both options for this config entry."""
        options = dict(self.config_entry.options)
        options[CONF_REFRESH_INTERVAL_MINUTES] = interval
        if preferred == AUTOMATIC_ADAPTER:
            options.pop(CONF_PREFERRED_ADAPTER, None)
        else:
            options[CONF_PREFERRED_ADAPTER] = preferred
        return self.async_create_entry(title="", data=options)
