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
    known_probe_ids: set[str] = set()

    def add_new_probes() -> None:
        new_ids = coordinator.probe_ids - known_probe_ids
        if not new_ids:
            return
        known_probe_ids.update(new_ids)
        async_add_entities(
            MeatMeetProbeDockedSensor(coordinator, probe_id)
            for probe_id in sorted(new_ids)
        )

    add_new_probes()
    entry.async_on_unload(coordinator.async_add_listener(add_new_probes))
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


class MeatMeetProbeDockedSensor(
    CoordinatorEntity[MeatMeetCoordinator], BinarySensorEntity
):
    """Diagnostic sensor showing whether a probe is docked in the base slot."""

    _attr_has_entity_name = True
    _attr_name = "Docked"
    _attr_icon = "mdi:dock-bottom"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: MeatMeetCoordinator, probe_id: str) -> None:
        super().__init__(coordinator)
        self._probe_id = probe_id
        self._attr_unique_id = f"{probe_id.replace(':', '')}_docked"
        probe = coordinator.probe(probe_id)
        number = probe["number"] if probe else "?"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, probe_id)},
            name=f"Probe {number}",
            manufacturer="MeatMeet",
            model="X Pro Probe",
            via_device=(DOMAIN, coordinator.address),
        )

    @property
    def is_on(self) -> bool | None:
        probe = self.coordinator.probe(self._probe_id)
        if probe is None or not self.coordinator.probe_is_fresh(self._probe_id):
            return None
        return bool(probe.get("docked"))

    @property
    def available(self) -> bool:
        return self.coordinator.probe_is_fresh(self._probe_id)
