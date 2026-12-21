from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeatMeetConfigEntry
from .const import BASE_NAME, DOMAIN, UNIT_CELSIUS, UNIT_FAHRENHEIT
from .coordinator import MeatMeetCoordinator


async def async_setup_entry(
    hass, entry: MeatMeetConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up X Pro select entities."""
    coordinator = entry.runtime_data
    async_add_entities([MeatMeetDisplayUnitSelect(coordinator)])


class MeatMeetDisplayUnitSelect(
    CoordinatorEntity[MeatMeetCoordinator], SelectEntity
):
    """Display unit (°F / °C) selector for the X Pro base station."""

    _attr_has_entity_name = True
    _attr_name = "Display unit"
    _attr_icon = "mdi:thermometer"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = [UNIT_FAHRENHEIT, UNIT_CELSIUS]

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_display_unit"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.get("display_unit")

    @property
    def available(self) -> bool:
        return self.coordinator.connected

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_display_unit(option)
