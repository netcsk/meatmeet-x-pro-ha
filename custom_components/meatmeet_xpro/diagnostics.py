from __future__ import annotations

from typing import Any

from homeassistant.components.bluetooth import async_last_service_info
from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant

from . import MeatMeetConfigEntry

TO_REDACT = {CONF_ADDRESS}


def _redact_raw_hex(raw_hex: str | None) -> str | None:
    """Mask the 6-byte probe MAC (bytes 5-10) in an A6 telemetry hex string."""
    if not raw_hex:
        return raw_hex
    parts = raw_hex.split()
    if len(parts) >= 11 and parts[0:3] == ["4d", "45", "a6"]:
        parts[5:11] = ["xx"] * 6
    return " ".join(parts)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: MeatMeetConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry with all MAC addresses redacted."""
    coordinator = entry.runtime_data
    info = async_last_service_info(hass, coordinator.address, connectable=True)
    last_frame = coordinator.data.get("last_frame")

    redacted_probes: dict[str, Any] = {}
    mac_aliases: dict[str, str] = {}
    for idx, (probe_id, probe_data) in enumerate(
        coordinator.data.get("probes", {}).items(), start=1
    ):
        alias = f"probe_{probe_data.get('number', idx)}_REDACTED"
        mac_aliases[probe_id] = alias
        probe_copy = dict(probe_data)
        if "raw_hex" in probe_copy:
            probe_copy["raw_hex"] = _redact_raw_hex(probe_copy["raw_hex"])
        redacted_probes[alias] = probe_copy

    redacted_targets = {
        mac_aliases.get(probe_id, f"probe_{idx}_REDACTED"): temp
        for idx, (probe_id, temp) in enumerate(
            coordinator.data.get("target_temps", {}).items(), start=1
        )
    }

    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "connection": {
            "connected": coordinator.connected,
            "data_is_fresh": coordinator.data_is_fresh,
            "last_frame": last_frame.isoformat() if last_frame else None,
            "rssi": info.rssi if info else None,
            "advertisement_seen": info is not None,
        },
        "display_unit": coordinator.data.get("display_unit"),
        "base_battery": coordinator.data.get("base_battery"),
        "base_usb_power": coordinator.data.get("base_usb_power"),
        "status_packets": coordinator.data.get("status_packets", {}),
        "last_raw_telemetry": _redact_raw_hex(
            coordinator.data.get("last_raw_telemetry")
        ),
        "gatt_characteristics": coordinator.data.get("gatt_characteristics", []),
        "target_temps": redacted_targets,
        "probes": redacted_probes,
    }
