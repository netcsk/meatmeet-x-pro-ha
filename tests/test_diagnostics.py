import json
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meatmeet_xpro.const import DOMAIN
from custom_components.meatmeet_xpro.coordinator import MeatMeetCoordinator
from custom_components.meatmeet_xpro.diagnostics import (
    async_get_config_entry_diagnostics,
)

SAMPLE_FRAME = bytearray.fromhex(
    "4d 45 a6 31 01 1f 02 67 29 05 38 95 08 15 00 64 "
    "b2 08 96 08 ae 08 c0 08 00 00 01 00"
)


async def test_diagnostics_redacts_base_and_probe_macs(hass: HomeAssistant) -> None:
    """Ensure base and probe MAC addresses are redacted from diagnostics."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_ADDRESS: "AA:BB:CC:DD:EE:FF"},
    )
    entry.add_to_hass(hass)

    coordinator = MeatMeetCoordinator(hass, entry)
    entry.runtime_data = coordinator
    coordinator._notification_handler(None, SAMPLE_FRAME)
    coordinator._state["target_temps"]["1F:02:67:29:05:38"] = 60.0

    with patch(
        "custom_components.meatmeet_xpro.diagnostics.async_last_service_info",
        return_value=SimpleNamespace(rssi=-62),
    ):
        diag = await async_get_config_entry_diagnostics(hass, entry)

    serialized = json.dumps(diag, default=str)

    assert "AA:BB:CC:DD:EE:FF" not in serialized
    assert "1F:02:67:29:05:38" not in serialized
    assert "1f 02 67 29 05 38" not in serialized.lower()
    assert diag["connection"]["rssi"] == -62
    assert diag["connection"]["advertisement_seen"] is True
    assert "probe_1_REDACTED" in diag["probes"]
    assert diag["probes"]["probe_1_REDACTED"]["raw_hex"].startswith(
        "4d 45 a6 31 01 xx xx xx xx xx xx"
    )

    coordinator._cancel_stale_timer()
