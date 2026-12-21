from __future__ import annotations

from dataclasses import dataclass

from .const import TELEMETRY_HEADER


@dataclass(frozen=True)
class ProbeReading:
    """A decoded X Pro probe telemetry frame."""

    number: int
    probe_id: str
    internals: tuple[float, ...]
    ambient: float
    battery: int
    docked: bool = False
    raw_hex: str = ""


@dataclass(frozen=True)
class StatusPacket:
    """A decoded short X Pro status frame."""

    command: int
    payload: int


def _mac_from_bytes(data: bytes) -> str:
    return ":".join(f"{byte:02X}" for byte in data)


def crc8_07(data: bytes) -> int:
    """Return CRC-8 with polynomial 0x07, init 0, no reflection."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x07) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc


def parse_packet(data: bytes) -> ProbeReading | StatusPacket | None:
    """Decode a supported X Pro BLE notification, otherwise return None."""
    if len(data) < 3 or data[0:2] != b"ME":
        return None

    # X Pro probe telemetry (e.g., ME A6 31 ... or ME A6 15 ...).
    if len(data) >= 24 and data[:3] == TELEMETRY_HEADER and data[3] in (0x31, 0x15):
        probe_number = data[4]
        probe_id = _mac_from_bytes(data[5:11])

        internals = (
            int.from_bytes(data[11:13], "little") / 100,
            int.from_bytes(data[16:18], "little") / 100,
            int.from_bytes(data[18:20], "little") / 100,
            int.from_bytes(data[20:22], "little") / 100,
            int.from_bytes(data[22:24], "little") / 100,
        )
        ambient = float(data[13])
        battery = min(100, max(0, data[15]))
        docked = data[27] == 0x00 if len(data) > 27 else False

        return ProbeReading(
            number=probe_number,
            probe_id=probe_id,
            internals=internals,
            ambient=ambient,
            battery=battery,
            docked=docked,
            raw_hex=data.hex(" "),
        )

    # Solicited 5-byte status packets: ME <command> 01 <payload>.
    if len(data) == 5 and data[3] == 0x01:
        return StatusPacket(command=data[2], payload=data[4])

    # Unsolicited 6-byte status packets: ME <command> 01 <payload> <crc>.
    if len(data) == 6 and data[3] == 0x01:
        if crc8_07(data[:5]) != data[5]:
            return None
        return StatusPacket(command=data[2], payload=data[4])

    return None
