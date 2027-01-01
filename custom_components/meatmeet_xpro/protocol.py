from __future__ import annotations

from dataclasses import dataclass

from .const import CMD_SET_TARGET_PREFIX, CMD_TARGET_TEMP_ACK, TELEMETRY_HEADER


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


@dataclass(frozen=True)
class TargetTemperaturePacket:
    """A decoded probe target temperature frame (0xA9)."""

    probe_id: str
    target_temp: float


def _mac_from_bytes(data: bytes) -> str:
    return ":".join(f"{byte:02X}" for byte in data)


def _bytes_from_mac(probe_id: str) -> bytes:
    return bytes.fromhex(probe_id.replace(":", ""))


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


def build_target_temperature_command(probe_id: str, temp_celsius: float) -> bytes:
    """Build a 12-byte command to set a probe's target temperature in Celsius."""
    mac_bytes = _bytes_from_mac(probe_id)
    if len(mac_bytes) != 6:
        raise ValueError(f"Invalid probe identifier: {probe_id}")
    raw_temp = max(0, min(65535, round(temp_celsius * 100)))
    return CMD_SET_TARGET_PREFIX + mac_bytes + raw_temp.to_bytes(2, "little")


def parse_packet(
    data: bytes,
) -> ProbeReading | StatusPacket | TargetTemperaturePacket | None:
    """Decode a supported X Pro BLE notification, otherwise return None."""
    if len(data) < 3 or data[0:2] != b"ME":
        return None

    # X Pro probe telemetry (e.g., ME A6 31 ... or ME A6 15 ...).
    if len(data) >= 24 and data[:3] == TELEMETRY_HEADER and data[3] in (0x31, 0x15):
        probe_number = data[4]
        probe_id = _mac_from_bytes(data[5:11])

        internals = (
            int.from_bytes(data[11:13], "little", signed=True) / 100,
            int.from_bytes(data[16:18], "little", signed=True) / 100,
            int.from_bytes(data[18:20], "little", signed=True) / 100,
            int.from_bytes(data[20:22], "little", signed=True) / 100,
            int.from_bytes(data[22:24], "little", signed=True) / 100,
        )
        ambient = float(int.from_bytes(data[13:14], "little", signed=True))
        battery = min(100, max(0, data[15]))
        docked = data[27] == 0x01 if len(data) > 27 else False

        return ProbeReading(
            number=probe_number,
            probe_id=probe_id,
            internals=internals,
            ambient=ambient,
            battery=battery,
            docked=docked,
            raw_hex=data.hex(" "),
        )

    # Probe target temperature ack (12 bytes) or unsolicited base update (13 bytes + CRC8).
    if data[2] == CMD_TARGET_TEMP_ACK and len(data) in (12, 13) and data[3] == 0x08:
        if len(data) == 13 and crc8_07(data[:12]) != data[12]:
            return None
        probe_id = _mac_from_bytes(data[4:10])
        target_temp = round(int.from_bytes(data[10:12], "little") / 100, 2)
        return TargetTemperaturePacket(probe_id=probe_id, target_temp=target_temp)

    # Solicited 5-byte status packets: ME <command> 01 <payload>.
    if len(data) == 5 and data[3] == 0x01:
        return StatusPacket(command=data[2], payload=data[4])

    # Unsolicited 6-byte status packets: ME <command> 01 <payload> <crc>.
    if len(data) == 6 and data[3] == 0x01:
        if crc8_07(data[:5]) != data[5]:
            return None
        return StatusPacket(command=data[2], payload=data[4])

    return None
