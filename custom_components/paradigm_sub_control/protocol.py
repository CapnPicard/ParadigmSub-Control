"""Text protocol sent over the Paradigm GATT characteristic."""

import re

SERVICE_UUID = "5461b27b-e747-4867-bb63-6d0397e5fb57"
CHARACTERISTIC_UUID = "e7add780-b042-4876-aae1-112855353cc1"
FIRMWARE_COMMAND = "IDS"
MAX_FRAME_SIZE = 256

_INTEGER = re.compile(r"[+-]?[0-9]{1,6}")


class ProtocolError(Exception):
    """The device did not reply with an expected protocol value."""


class FrameBuffer:
    """Reassemble serial frames split across BLE indications."""

    def __init__(self) -> None:
        self._buffer = bytearray()

    def feed(self, data: bytes) -> list[str]:
        """Return each complete ASCII frame, omitting its delimiter."""
        self._buffer.extend(data)
        chunks = self._buffer.split(b";")
        self._buffer[:] = chunks.pop()
        if len(self._buffer) > MAX_FRAME_SIZE:
            self._buffer.clear()

        frames = []
        for chunk in chunks:
            if not 0 < len(chunk) <= MAX_FRAME_SIZE:
                continue
            try:
                frames.append(chunk.decode("ascii"))
            except UnicodeDecodeError:
                continue
        return frames


def query(command: str) -> bytes:
    """Encode a request for a property value."""
    return f"{command}?;".encode("ascii")


def set_value(command: str, value: int) -> bytes:
    """Encode a validated property update."""
    return f"{command}{value:d};".encode("ascii")


def parse_integer(payload: str) -> int:
    """Decode the numeric portion of a setting reply."""
    if not _INTEGER.fullmatch(payload):
        raise ProtocolError(f"Unexpected numeric value: {payload!r}")
    return int(payload)
