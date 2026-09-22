from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeatMeetConfigEntry
from .const import BASE_NAME, DOMAIN
from .coordinator import MeatMeetCoordinator


async def async_setup_entry(
    hass, entry: MeatMeetConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up X Pro binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            MeatMeetConnectedSensor(coordinator),
            MeatMeetUSBPowerSensor(coordinator),
        ]
    )


class MeatMeetConnectedSensor(
    CoordinatorEntity[MeatMeetCoordinator], BinarySensorEntity
):
    """Diagnostic sensor showing whether the base has a live BLE connection."""

    _attr_has_entity_name = True
    _attr_name = "Connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_connected"
        self._attr_device_info = self._base_device_info(coordinator)

    @staticmethod
    def _base_device_info(coordinator: MeatMeetCoordinator) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        return self.coordinator.connected


class MeatMeetUSBPowerSensor(
    CoordinatorEntity[MeatMeetCoordinator], BinarySensorEntity
):
    """Diagnostic sensor showing whether the X Pro base has USB power."""

    _attr_has_entity_name = True
    _attr_name = "USB Power"
    _attr_device_class = BinarySensorDeviceClass.POWER
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_base_usb_power"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get("base_usb_power")

    @property
    def available(self) -> bool:
        return self.coordinator.data.get("base_usb_power") is not None
