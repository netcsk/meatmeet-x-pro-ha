from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .coordinator import MeatMeetCoordinator

PLATFORMS = ["binary_sensor", "number", "select", "sensor", "switch"]
type MeatMeetConfigEntry = ConfigEntry[MeatMeetCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: MeatMeetConfigEntry) -> bool:
    """Set up MeatMeet X Pro from a config entry."""
    coordinator = MeatMeetCoordinator(hass, entry)
    entry.runtime_data = coordinator

    await coordinator.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: MeatMeetConfigEntry
) -> bool:
    """Unload a MeatMeet X Pro config entry."""
    if not (
        unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    ):
        return False

    await entry.runtime_data.async_stop()
    return unload_ok
