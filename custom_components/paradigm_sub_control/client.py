"""Short-lived, serialized BLE sessions for subwoofer control."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from bleak import BleakError
from bleak.backends.device import BLEDevice
from bleak_retry_connector import establish_connection
from habluetooth.usage import HaBleakClientWithServiceCache
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry

from .const import AUTOMATIC_ADAPTER, DOMAIN, EVENT_BLUETOOTH_ACTIVITY
from .profiles import Profile, Setting
from .protocol import (
    CHARACTERISTIC_UUID,
    FIRMWARE_COMMAND,
    SERVICE_UUID,
    FrameBuffer,
    ProtocolError,
    parse_integer,
    query,
    set_value,
)

_LOGGER = logging.getLogger(__name__)
REPLY_TIMEOUT = 2


class DeviceError(Exception):
    """The subwoofer could not be reached or queried."""


class PreferredAdapterClient(HaBleakClientWithServiceCache):
    """Choose a preferred scanner while retaining HA's backend and slot handling."""

    def __init__(self, device: BLEDevice, *, preferred_adapter: str, **kwargs) -> None:
        super().__init__(device, **kwargs)
        self._target_address = device.address
        self._preferred_adapter = preferred_adapter
        self._tried_preferred = False

    async def connect(self, **kwargs) -> None:
        """Report adapter I/O failures to the connection retry helper."""
        try:
            await super().connect(**kwargs)
        except OSError as err:
            raise BleakError(str(err)) from err

    def _async_get_best_available_backend_and_device(self, manager):
        # The HA wrapper normally reselects the route from the address, even
        # when passed a scanner-specific BLEDevice. Keep the override per client.
        candidates = manager.async_scanner_devices_by_address(
            self._target_address, True
        )
        if not self._tried_preferred:
            for item in candidates:
                if item.scanner.source != self._preferred_adapter:
                    continue
                if backend := self._async_get_backend_for_ble_device(
                    manager, item.scanner, item.ble_device
                ):
                    self._tried_preferred = True
                    return backend
                break
        else:
            # The retry connector calls this again after a connection failure.
            alternatives = sorted(
                (
                    item
                    for item in candidates
                    if item.scanner.source != self._preferred_adapter
                ),
                key=lambda item: item.advertisement.rssi,
                reverse=True,
            )
            rssi_diff = (
                alternatives[0].advertisement.rssi - alternatives[1].advertisement.rssi
                if len(alternatives) > 1
                else 0
            )
            for item in sorted(
                alternatives,
                key=lambda item: item.score_connection_path(rssi_diff),
                reverse=True,
            ):
                if backend := self._async_get_backend_for_ble_device(
                    manager, item.scanner, item.ble_device
                ):
                    return backend
        return super()._async_get_best_available_backend_and_device(manager)


@dataclass(frozen=True, slots=True)
class DeviceState:
    """Settings reported by the subwoofer."""

    values: dict[str, int]
    firmware: str | None = None


class Session:
    """Send requests and collect framed indications from one connection."""

    def __init__(self, client: HaBleakClientWithServiceCache) -> None:
        self.client = client
        self._buffer = FrameBuffer()
        self._pending: tuple[str, asyncio.Future[str]] | None = None

    def receive(self, _characteristic, data: bytearray) -> None:
        """Route complete frames to the current query."""
        for frame in self._buffer.feed(data):
            if self._pending is None:
                continue
            command, reply = self._pending
            if not reply.done() and frame.startswith(command):
                reply.set_result(frame[len(command) :])

    async def request(self, command: str) -> str:
        """Read a setting after registering its response handler."""
        future = asyncio.get_running_loop().create_future()
        self._pending = (command, future)
        try:
            async with asyncio.timeout(REPLY_TIMEOUT):
                await self.client.write_gatt_char(
                    CHARACTERISTIC_UUID, query(command), response=True
                )
                return await future
        finally:
            self._pending = None
            if not future.done():
                future.cancel()

    async def read(self, setting: Setting) -> int:
        """Read a setting and verify that its value belongs to the profile."""
        value = parse_integer(await self.request(setting.command))
        if not setting.accepts(value):
            raise ProtocolError(f"Unsupported {setting.command} value: {value}")
        return value


class SubwooferClient:
    """Connect via whichever connectable adapter Home Assistant selects."""

    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        profile: Profile,
        preferred_adapter: str | None = None,
        *,
        config_entry_id: str | None = None,
    ) -> None:
        self.hass = hass
        self.address = address
        self.profile = profile
        self.preferred_adapter = preferred_adapter
        self._config_entry_id = config_entry_id
        self._lock = asyncio.Lock()

    def _log_connection(self, message: str) -> None:
        """Record the Bluetooth transition under the subwoofer's activity."""
        _LOGGER.debug("%s: %s", self.profile.model, message)
        if self._config_entry_id is None or not self.hass.services.has_service(
            "logbook", "log"
        ):
            return
        devices = device_registry.async_entries_for_config_entry(
            device_registry.async_get(self.hass), self._config_entry_id
        )
        device = next(
            (
                device
                for device in devices
                if (DOMAIN, self.address) in device.identifiers
            ),
            None,
        )
        if device is not None:
            self.hass.bus.async_fire(
                EVENT_BLUETOOTH_ACTIVITY,
                {
                    "name": self.profile.model,
                    "message": message,
                    "device_id": device.id,
                },
            )

    @asynccontextmanager
    async def _session(self) -> AsyncIterator[Session]:
        """Resolve the device, enable indications, then disconnect on exit."""
        async with self._lock:
            device = bluetooth.async_ble_device_from_address(
                self.hass, self.address, connectable=True
            )
            if device is None:
                raise DeviceError("No connectable BLE advertisement for the subwoofer")
            client = None
            try:
                preferred = self.preferred_adapter
                client_class = HaBleakClientWithServiceCache
                kwargs = {}
                if preferred and preferred != AUTOMATIC_ADAPTER:
                    client_class = PreferredAdapterClient
                    kwargs = {"preferred_adapter": preferred}
                client = await establish_connection(
                    client_class,
                    device,
                    self.profile.model,
                    max_attempts=2,
                    **kwargs,
                )
                self._log_connection("Bluetooth connected")
                service = client.services.get_service(SERVICE_UUID)
                characteristic = (
                    service.get_characteristic(CHARACTERISTIC_UUID) if service else None
                )
                if characteristic is None or not {"write", "indicate"} <= set(
                    characteristic.properties
                ):
                    raise DeviceError(
                        "Expected Paradigm GATT characteristic is missing"
                    )
                session = Session(client)
                await client.start_notify(characteristic, session.receive)
                yield session
            except (BleakError, OSError, TimeoutError, ProtocolError) as err:
                raise DeviceError(str(err) or type(err).__name__) from err
            finally:
                if client is not None and client.is_connected:
                    try:
                        async with asyncio.timeout(5):
                            await client.disconnect()
                    except (BleakError, OSError, TimeoutError):
                        _LOGGER.debug(
                            "Could not disconnect cleanly from %s", self.profile.model
                        )
                if client is not None and not client.is_connected:
                    self._log_connection("Bluetooth disconnected")

    async def probe(self) -> None:
        """Confirm the device with a read before creating its config entry."""
        async with self._session() as session:
            await session.read(self.profile.settings[0])

    async def read_state(self, previous: DeviceState | None) -> DeviceState:
        """Read the controls. Firmware is queried once per loaded entry."""
        values: dict[str, int] = {}
        firmware = previous.firmware if previous else None
        async with self._session() as session:
            for setting in self.profile.settings:
                try:
                    values[setting.key] = await session.read(setting)
                except (TimeoutError, ProtocolError):
                    if setting.key == "volume":
                        raise
                    _LOGGER.debug("No valid %s from %s", setting.command, self.address)
            if firmware is None:
                try:
                    firmware = await session.request(FIRMWARE_COMMAND) or None
                except TimeoutError:
                    _LOGGER.debug("No firmware reply from %s", self.address)
        return DeviceState(values, firmware)

    async def write_setting(
        self, setting: Setting, value: int, related: tuple[Setting, ...] = ()
    ) -> dict[str, int]:
        """Set one property and read the resulting device values back."""
        if not setting.accepts(value):
            raise DeviceError(f"Value {value} is outside the supported range")
        async with self._session() as session:
            async with asyncio.timeout(REPLY_TIMEOUT):
                await session.client.write_gatt_char(
                    CHARACTERISTIC_UUID,
                    set_value(setting.command, value),
                    response=True,
                )
            values = {setting.key: await session.read(setting)}
            for other in related:
                try:
                    values[other.key] = await session.read(other)
                except (TimeoutError, ProtocolError):
                    _LOGGER.debug(
                        "No valid %s after writing %s", other.command, setting.command
                    )
        return values
