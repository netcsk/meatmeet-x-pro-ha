from unittest.mock import MagicMock

from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meatmeet_xpro.const import DOMAIN, UNIT_FAHRENHEIT
from custom_components.meatmeet_xpro.coordinator import MeatMeetCoordinator

# 28-byte probe frames (index 13 = ambient C, index 27 = docked: 0x01 docked, 0x00 active)
PROBE_1_UNDOCKED = bytearray.fromhex(
    "4d 45 a6 31 01 1f 02 67 29 05 38 95 08 15 00 64 "
    "b2 08 96 08 ae 08 c0 08 00 00 01 00"
)
PROBE_1_DOCKED = bytearray.fromhex(
    "4d 45 a6 31 01 1f 02 67 29 05 38 95 08 15 00 64 "
    "b2 08 96 08 ae 08 c0 08 00 00 01 01"
)
PROBE_2_UNDOCKED = bytearray.fromhex(
    "4d 45 a6 31 02 1f 02 68 22 01 6a e9 08 19 00 64 "
    "f2 08 f2 08 f2 08 f2 08 00 00 01 00"
)
PROBE_2_DOCKED = bytearray.fromhex(
    "4d 45 a6 31 02 1f 02 68 22 01 6a e9 08 19 00 64 "
    "f2 08 f2 08 f2 08 f2 08 00 00 01 01"
)


def _make_coordinator(hass: HomeAssistant) -> MeatMeetCoordinator:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_ADDRESS: "AA:BB:CC:DD:EE:FF"},
    )
    entry.add_to_hass(hass)
    return MeatMeetCoordinator(hass, entry)


async def test_ambient_average_and_dock_keepalive(hass: HomeAssistant) -> None:
    """Test Ambient Average and dock-aware keep-alive across 1, 2, and 0 active probes."""
    coordinator = _make_coordinator(hass)
    coordinator._client = MagicMock(is_connected=True)
    coordinator._state["connected"] = True

    # 1 probe active (21°C), 1 docked -> uses single active probe, keep-alive stays active.
    coordinator._notification_handler(None, PROBE_1_UNDOCKED)
    coordinator._notification_handler(None, PROBE_2_DOCKED)
    assert coordinator.ambient_average == 21.0
    assert coordinator.all_probes_docked is False
    assert coordinator.should_keep_alive is True

    # Both probes active (21°C and 25°C) -> averages both.
    coordinator._notification_handler(None, PROBE_2_UNDOCKED)
    assert coordinator.ambient_average == 23.0
    assert coordinator.should_keep_alive is True

    # Both probes docked -> Ambient Average clears and keep-alive pauses.
    coordinator._notification_handler(None, PROBE_1_DOCKED)
    coordinator._notification_handler(None, PROBE_2_DOCKED)
    assert coordinator.ambient_average is None
    assert coordinator.all_probes_docked is True
    assert coordinator.should_keep_alive is False

    coordinator._cancel_stale_timer()


async def test_base_status_clears_on_disconnect(hass: HomeAssistant) -> None:
    """Test base battery, USB power, and display unit parsing and disconnect cleanup."""
    coordinator = _make_coordinator(hass)
    mock_client = MagicMock()
    mock_client.is_connected = True
    coordinator._client = mock_client
    coordinator._state["connected"] = True

    coordinator._notification_handler(None, bytearray.fromhex("4D 45 83 01 00"))
    coordinator._notification_handler(None, bytearray.fromhex("4D 45 86 01 54"))
    coordinator._notification_handler(None, bytearray.fromhex("4D 45 87 01 01"))

    assert coordinator.data["display_unit"] == UNIT_FAHRENHEIT
    assert coordinator.data["base_battery"] == 84
    assert coordinator.data["base_usb_power"] is True

    await coordinator._disconnect()
    assert coordinator.data["connected"] is False
    assert coordinator.data["base_battery"] is None
    assert coordinator.data["base_usb_power"] is None


async def test_ambient_average_clears_on_disconnect_and_stale(
    hass: HomeAssistant,
) -> None:
    """Test Ambient Average clears immediately on disconnect and after stale expiry."""
    coordinator = _make_coordinator(hass)
    mock_client = MagicMock(is_connected=True)
    coordinator._client = mock_client
    coordinator._state["connected"] = True

    coordinator._notification_handler(None, PROBE_1_UNDOCKED)
    assert coordinator.ambient_average == 21.0

    # Disconnecting clears ambient_average immediately without waiting 60s.
    mock_client.is_connected = False
    await coordinator._disconnect()
    assert coordinator.ambient_average is None

    coordinator._cancel_stale_timer()
