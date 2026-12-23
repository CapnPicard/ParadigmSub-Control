"""Short-lived, serialized BLE sessions for subwoofer control."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from bleak import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry

from .const import DOMAIN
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


@dataclass(frozen=True, slots=True)
class DeviceState:
    """Settings reported by the subwoofer."""

    values: dict[str, int]
    firmware: str | None = None


class Session:
    """Send requests and collect framed indications from one connection."""

    def __init__(self, client: BleakClientWithServiceCache) -> None:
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

    def __init__(self, hass: HomeAssistant, address: str, profile: Profile) -> None:
        self.hass = hass
        self.address = address
        self.profile = profile
        self._lock = asyncio.Lock()

    async def _log_connection(self, message: str) -> None:
        """Record the Bluetooth transition under the subwoofer's activity."""
        _LOGGER.debug("%s: %s", self.profile.model, message)
        if not self.hass.services.has_service("logbook", "log"):
            return
        entity_id = entity_registry.async_get(self.hass).async_get_entity_id(
            "number", DOMAIN, f"{self.address}_volume"
        )
        if entity_id is not None:
            await self.hass.services.async_call(
                "logbook",
                "log",
                {
                    "name": self.profile.model,
                    "message": message,
                    "entity_id": entity_id,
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
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    device,
                    self.profile.model,
                    max_attempts=2,
                )
                await self._log_connection("Bluetooth connected")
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
                    await self._log_connection("Bluetooth disconnected")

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
