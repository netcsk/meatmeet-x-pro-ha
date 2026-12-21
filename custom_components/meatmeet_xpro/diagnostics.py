from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.bluetooth import async_last_service_info
from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant

from . import MeatMeetConfigEntry


TO_REDACT = {CONF_ADDRESS}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: MeatMeetConfigEntry
) -> dict[str, Any]:
    """Return non-secret diagnostics for a MeatMeet X Pro config entry."""
    coordinator = entry.runtime_data
    info = async_last_service_info(hass, coordinator.address, connectable=True)

    probes: dict[str, Any] = {}
    for probe_id, data in coordinator.data.get("probes", {}).items():
        probes[probe_id] = {
            **data,
            "last_seen": (
                data["last_seen"].isoformat()
                if isinstance(data.get("last_seen"), datetime)
                else data.get("last_seen")
            ),
        }

    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "connection": {
            "connected": coordinator.connected,
            "data_is_fresh": coordinator.data_is_fresh,
            "last_frame": (
                coordinator.data["last_frame"].isoformat()
                if coordinator.data.get("last_frame")
                else None
            ),
            "rssi": info.rssi if info else None,
            "advertisement_seen": info is not None,
        },
        "base_usb_power": coordinator.data.get("base_usb_power"),
        "status_packets": coordinator.data.get("status_packets", {}),
        "last_raw_telemetry": coordinator.data.get("last_raw_telemetry"),
        "gatt_characteristics": coordinator.data.get("gatt_characteristics", []),
        "probes": probes,
    }
