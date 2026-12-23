"""Test configuration and control against the observed V10 BLE protocol."""

from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from habluetooth import wrappers
from homeassistant import bootstrap, loader
from homeassistant.components.logbook.services import async_setup_services
from homeassistant.config_entries import ConfigEntries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry, entity_registry, translation

from custom_components.paradigm_sub_control import client, config_flow, logbook
from custom_components.paradigm_sub_control.const import (
    AUTOMATIC_ADAPTER,
    CONF_PREFERRED_ADAPTER,
    CONF_REFRESH_INTERVAL_MINUTES,
    DOMAIN,
    EVENT_BLUETOOTH_ACTIVITY,
)
from custom_components.paradigm_sub_control.protocol import (
    CHARACTERISTIC_UUID,
    SERVICE_UUID,
)

ADDRESS = "00:00:00:00:00:01"
OTHER_ADDRESS = "00:00:00:00:00:02"
SETTINGS = {
    "VOL": "-2",
    "LMD": "1",
    "TSS": "0",
    "TSF": "20",
    "ARCEN": "0",
    "PHA": "0",
    "POL": "0",
    "LBS": "0",
    "LPS": "0",
    "LPF": "120",
    "LPO": "3",
    "IDS": "0.2.7268",
}


class FakeSubwoofer:
    """Keep settings across BLE sessions and return fragmented indications."""

    def __init__(self) -> None:
        self.values = SETTINGS.copy()
        self.writes = []
        self.ignore_setting = None
        self.characteristic = SimpleNamespace(properties=["write", "indicate"])
        self.service = SimpleNamespace(
            get_characteristic=lambda uuid: (
                self.characteristic if uuid == CHARACTERISTIC_UUID else None
            )
        )
        self.services = SimpleNamespace(
            get_service=lambda uuid: self.service if uuid == SERVICE_UUID else None
        )
        self.handler = None
        self.is_connected = False

    async def connect(self, *_args, **_kwargs):
        assert not self.is_connected
        self.is_connected = True
        return self

    async def start_notify(self, characteristic, handler):
        assert characteristic is self.characteristic
        self.handler = handler

    async def write_gatt_char(self, uuid, data, *, response):
        assert uuid == CHARACTERISTIC_UUID and response and self.is_connected
        text = data.decode("ascii").removesuffix(";")
        self.writes.append(text)
        if text.endswith("?"):
            command = text[:-1]
        else:
            command = next(
                key
                for key in sorted(self.values, key=len, reverse=True)
                if text.startswith(key)
            )
            if command != self.ignore_setting:
                self.values[command] = text[len(command) :]
        reply = f"{command}{self.values[command]};".encode("ascii")
        self.handler(self.characteristic, bytearray(reply[:1]))
        self.handler(self.characteristic, bytearray(reply[1:]))

    async def disconnect(self):
        self.is_connected = False


@pytest.fixture
async def install(monkeypatch, tmp_path):
    """Start Home Assistant with a fake connectable Bluetooth adapter."""
    hass = HomeAssistant(str(tmp_path))
    hass.config.skip_pip = True
    (tmp_path / "custom_components").symlink_to(
        Path(client.__file__).resolve().parents[1]
    )
    loader.async_setup(hass)
    hass.config.components.add("bluetooth")
    hass.config_entries = ConfigEntries(hass, {})
    assert await bootstrap.async_load_base_functionality(hass)

    sub = FakeSubwoofer()
    monkeypatch.setattr(client, "establish_connection", sub.connect)
    monkeypatch.setattr(client.bluetooth, "async_ble_device_from_address", Mock())
    monkeypatch.setattr(
        client.bluetooth, "async_scanner_devices_by_address", Mock(return_value=[])
    )
    advertisements = [
        SimpleNamespace(name="SW110|Basement\x00\x00", address=ADDRESS),
        SimpleNamespace(name="SW110|Theatre", address=OTHER_ADDRESS),
        SimpleNamespace(name="SW110x|Defiance X10", address="00:00:00:00:00:03"),
    ]
    monkeypatch.setattr(
        config_flow.bluetooth,
        "async_discovered_service_info",
        lambda *_args, **_kwargs: advertisements,
    )
    try:
        yield hass, sub, advertisements[0]
    finally:
        for entry in hass.config_entries.async_entries(DOMAIN):
            await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_stop(force=True)


async def add_discovered(hass, advertisement):
    """Run the Bluetooth configuration flow via the HA flow manager."""
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "bluetooth"}, data=advertisement
    )
    assert flow["type"] is FlowResultType.FORM
    assert flow["step_id"] == "confirm"
    return await hass.config_entries.flow.async_configure(flow["flow_id"], {})


def controls(hass):
    """Map setting keys to the resulting Home Assistant entities."""
    return {
        entity.unique_id.removeprefix(f"{ADDRESS}_"): entity.entity_id
        for entity in entity_registry.async_get(hass).entities.values()
        if entity.platform == DOMAIN
    }


@pytest.mark.asyncio
async def test_discovery_registers_all_v10_controls(install):
    hass, sub, advertisement = install
    result = await add_discovered(hass, advertisement)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Basement"
    await hass.async_block_till_done()

    device_controls = controls(hass)
    assert len(device_controls) == 11
    assert hass.states.get(device_controls["volume"]).state == "-2"
    assert hass.states.get(device_controls["listening_mode"]).state == "movie"
    assert hass.states.get(device_controls["sweep_mode"]).state == "off"
    assert hass.states.get(device_controls["arc"]).state == "off"
    assert all(command.endswith("?") for command in sub.writes)
    assert not sub.is_connected


@pytest.mark.asyncio
async def test_bluetooth_session_appears_in_device_activity(install):
    hass, _, advertisement = install
    result = await add_discovered(hass, advertisement)
    await hass.async_block_till_done()
    async_setup_services(hass)

    entries = []
    hass.bus.async_listen(EVENT_BLUETOOTH_ACTIVITY, entries.append)
    await result["result"].runtime_data.async_refresh()
    await hass.async_block_till_done()

    register = Mock()
    logbook.async_describe_events(hass, register)
    domain, event_type, describe = register.call_args.args
    assert (domain, event_type) == (DOMAIN, EVENT_BLUETOOTH_ACTIVITY)
    assert [describe(event)["message"] for event in entries] == [
        "Bluetooth connected",
        "Bluetooth disconnected",
    ]
    (device,) = device_registry.async_entries_for_config_entry(
        device_registry.async_get(hass), result["result"].entry_id
    )
    assert all(event.data["device_id"] == device.id for event in entries)
    assert all(describe(event)["name"] == "Basement" for event in entries)
    assert all("entity_id" not in describe(event) for event in entries)


@pytest.mark.asyncio
async def test_manual_flow_offers_devices_without_entering_an_address(install):
    hass, _, _ = install
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert flow["type"] is FlowResultType.FORM
    picker = next(iter(flow["data_schema"].schema.values()))
    assert [option["value"] for option in picker.config["options"]] == [
        ADDRESS,
        OTHER_ADDRESS,
    ]
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"address": ADDRESS}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    again = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    picker = next(iter(again["data_schema"].schema.values()))
    assert [option["value"] for option in picker.config["options"]] == [OTHER_ADDRESS]


@pytest.mark.asyncio
@pytest.mark.parametrize("source", ["user", "bluetooth"])
async def test_multiple_adapters_are_optional_and_can_be_changed(install, source):
    hass, _, advertisement = install
    client.bluetooth.async_scanner_devices_by_address.return_value = [
        SimpleNamespace(scanner=SimpleNamespace(source="local", name="Local adapter")),
        SimpleNamespace(scanner=SimpleNamespace(source="proxy", name="Theatre proxy")),
    ]
    flow = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": source},
        data=advertisement if source == "bluetooth" else None,
    )
    if source == "user":
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"address": ADDRESS}
        )
    assert flow["step_id"] == "confirm"
    field, selector = next(iter(flow["data_schema"].schema.items()))
    assert field.default() == AUTOMATIC_ADAPTER
    assert [option["value"] for option in selector.config["options"]] == [
        AUTOMATIC_ADAPTER,
        "local",
        "proxy",
    ]
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_PREFERRED_ADAPTER: "proxy"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = result["result"]
    assert entry.runtime_data.client.preferred_adapter == "proxy"

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {CONF_PREFERRED_ADAPTER: AUTOMATIC_ADAPTER}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.runtime_data.client.preferred_adapter is None


@pytest.mark.asyncio
async def test_refresh_interval_is_per_subwoofer_and_does_not_delay_commands(install):
    hass, sub, advertisement = install
    first = (await add_discovered(hass, advertisement))["result"]
    second = (
        await add_discovered(
            hass, SimpleNamespace(name="SW110|Theatre", address=OTHER_ADDRESS)
        )
    )["result"]
    await hass.async_block_till_done()
    assert first.runtime_data.update_interval == timedelta(minutes=1)
    assert second.runtime_data.update_interval == timedelta(minutes=1)

    flow = await hass.config_entries.options.async_init(first.entry_id)
    assert flow["data_schema"]({})[CONF_REFRESH_INTERVAL_MINUTES] == 1
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {CONF_REFRESH_INTERVAL_MINUTES: 5}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert first.runtime_data.update_interval == timedelta(minutes=5)
    assert second.runtime_data.update_interval == timedelta(minutes=1)

    volume = controls(hass)["volume"]
    sub.writes.clear()
    await hass.services.async_call(
        "number", "set_value", {"entity_id": volume, "value": -3}, blocking=True
    )
    assert sub.writes == ["VOL-3", "VOL?"]
    assert hass.states.get(volume).state == "-3"


def test_preferred_route_and_failover_use_home_assistant_backends(monkeypatch):
    device = BLEDevice(ADDRESS, "Defiance V10", {})
    preferred = SimpleNamespace(
        scanner=SimpleNamespace(source="proxy"), ble_device=device
    )
    alternate = SimpleNamespace(
        scanner=SimpleNamespace(source="local"),
        ble_device=device,
        advertisement=SimpleNamespace(rssi=-45),
        score_connection_path=lambda _: -45,
    )
    manager = Mock()
    manager.async_scanner_devices_by_address.return_value = [alternate, preferred]
    monkeypatch.setattr(wrappers, "get_manager", lambda: manager)
    backend = Mock(side_effect=lambda _manager, scanner, _device: scanner.source)
    monkeypatch.setattr(
        client.PreferredAdapterClient, "_async_get_backend_for_ble_device", backend
    )
    automatic = Mock(return_value="automatic route")
    monkeypatch.setattr(
        wrappers.HaBleakClientWrapper,
        "_async_get_best_available_backend_and_device",
        automatic,
    )

    preferred_client = client.PreferredAdapterClient(device, preferred_adapter="proxy")
    assert (
        preferred_client._async_get_best_available_backend_and_device(manager)
        == "proxy"
    )
    assert (
        preferred_client._async_get_best_available_backend_and_device(manager)
        == "local"
    )
    automatic.assert_not_called()

    manager.async_scanner_devices_by_address.return_value = [alternate]
    missing_client = client.PreferredAdapterClient(device, preferred_adapter="proxy")
    assert (
        missing_client._async_get_best_available_backend_and_device(manager)
        == "automatic route"
    )

    manager.async_scanner_devices_by_address.return_value = [alternate, preferred]
    backend.side_effect = lambda *_args: None
    busy_client = client.PreferredAdapterClient(device, preferred_adapter="proxy")
    assert (
        busy_client._async_get_best_available_backend_and_device(manager)
        == "automatic route"
    )


@pytest.mark.asyncio
async def test_select_labels_fall_back_to_english_in_french(install):
    hass, _, _ = install
    labels = await translation.async_get_translations(hass, "fr", "entity", {DOMAIN})
    prefix = f"component.{DOMAIN}.entity.select."
    assert {
        key.removeprefix(prefix): value
        for key, value in labels.items()
        if key.startswith(prefix) and ".state." in key
    } == {
        "listening_mode.state.music": "Music",
        "listening_mode.state.movie": "Movie",
        "listening_mode.state.night": "Night",
        "sweep_mode.state.off": "Off",
        "sweep_mode.state.sweep": "Sweep",
        "sweep_mode.state.hold": "Hold frequency",
        "polarity.state.normal": "Normal",
        "polarity.state.inverted": "Inverted",
        "low_pass_order.state.third": "Third order",
        "low_pass_order.state.fourth": "Fourth order",
    }


@pytest.mark.asyncio
async def test_services_set_and_confirm_device_values(install):
    hass, sub, advertisement = install
    await add_discovered(hass, advertisement)
    await hass.async_block_till_done()
    device_controls = controls(hass)

    for domain, service, key, data, command, expected in (
        ("number", "set_value", "volume", {"value": -3}, "VOL-3", "-3"),
        (
            "select",
            "select_option",
            "listening_mode",
            {"option": "night"},
            "LMD2",
            "night",
        ),
        ("select", "select_option", "sweep_mode", {"option": "hold"}, "TSS2", "hold"),
        (
            "select",
            "select_option",
            "polarity",
            {"option": "inverted"},
            "POL1",
            "inverted",
        ),
        (
            "select",
            "select_option",
            "low_pass_order",
            {"option": "fourth"},
            "LPO4",
            "fourth",
        ),
        ("switch", "turn_on", "arc", {}, "ARCEN1", "on"),
    ):
        entity_id = device_controls[key]
        await hass.services.async_call(
            domain, service, {"entity_id": entity_id, **data}, blocking=True
        )
        assert command in sub.writes
        assert hass.states.get(entity_id).state == expected
        assert not sub.is_connected

    sub.ignore_setting = "VOL"
    entity_id = device_controls["volume"]
    with pytest.raises(HomeAssistantError, match="reported a different value"):
        await hass.services.async_call(
            "number", "set_value", {"entity_id": entity_id, "value": -4}, blocking=True
        )
    assert hass.states.get(entity_id).state == "-3"


@pytest.mark.asyncio
async def test_failed_probe_keeps_confirmation_open(install, monkeypatch):
    hass, _, advertisement = install
    monkeypatch.setattr(
        client, "establish_connection", AsyncMock(side_effect=BleakError)
    )
    result = await add_discovered(hass, advertisement)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert not hass.config_entries.async_entries(DOMAIN)
