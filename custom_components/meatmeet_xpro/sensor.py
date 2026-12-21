from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.bluetooth import async_last_service_info
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfTemperature,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeatMeetConfigEntry
from .const import BASE_NAME, DOMAIN
from .coordinator import MeatMeetCoordinator


@dataclass(frozen=True, kw_only=True)
class MeatMeetSensorDescription(SensorEntityDescription):
    """Describe an X Pro sensor."""

    value_fn: Callable[[dict], float | int | None]


SENSORS: tuple[MeatMeetSensorDescription, ...] = (
    MeatMeetSensorDescription(
        key="tip",
        name="Tip Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda probe: probe["internals"][0],
    ),
    MeatMeetSensorDescription(
        key="internal_2",
        name="Internal Temperature 2",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda probe: probe["internals"][1],
    ),
    MeatMeetSensorDescription(
        key="internal_3",
        name="Internal Temperature 3",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda probe: probe["internals"][2],
    ),
    MeatMeetSensorDescription(
        key="internal_4",
        name="Internal Temperature 4",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda probe: probe["internals"][3],
    ),
    MeatMeetSensorDescription(
        key="handle",
        name="Handle Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda probe: probe["internals"][4],
    ),
    MeatMeetSensorDescription(
        key="minimum",
        name="Minimum Internal Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda probe: min(probe["internals"]),
    ),
    MeatMeetSensorDescription(
        key="ambient",
        name="Ambient Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda probe: probe["ambient"],
    ),
    MeatMeetSensorDescription(
        key="battery",
        name="Battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda probe: probe["battery"],
    ),
)


async def async_setup_entry(
    hass, entry: MeatMeetConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up X Pro sensors."""
    coordinator = entry.runtime_data
    known_probe_ids: set[str] = set()

    def add_new_probes() -> None:
        new_ids = coordinator.probe_ids - known_probe_ids
        if not new_ids:
            return
        known_probe_ids.update(new_ids)
        async_add_entities(
            MeatMeetSensor(coordinator, probe_id, description)
            for probe_id in sorted(new_ids)
            for description in SENSORS
        )

    add_new_probes()
    entry.async_on_unload(coordinator.async_add_listener(add_new_probes))
    async_add_entities(
        [
            MeatMeetBaseAmbientAverageSensor(coordinator),
            MeatMeetBaseBatterySensor(coordinator),
            MeatMeetRssiSensor(coordinator),
        ]
    )


class MeatMeetSensor(CoordinatorEntity[MeatMeetCoordinator], SensorEntity):
    """A single X Pro probe sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MeatMeetCoordinator,
        probe_id: str,
        description: MeatMeetSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self._probe_id = probe_id
        self.entity_description = description
        self._attr_unique_id = f"{probe_id.replace(':', '')}_{description.key}"
        self._attr_device_info = self._probe_device_info(coordinator, probe_id)

    @staticmethod
    def _probe_device_info(coordinator: MeatMeetCoordinator, probe_id: str) -> DeviceInfo:
        probe = coordinator.probe(probe_id)
        number = probe["number"] if probe else "?"
        return DeviceInfo(
            identifiers={(DOMAIN, probe_id)},
            name=f"Probe {number}",
            manufacturer="MeatMeet",
            model="X Pro Probe",
            via_device=(DOMAIN, coordinator.address),
        )

    @property
    def native_value(self) -> float | int | None:
        if not self.available:
            return None
        probe = self.coordinator.probe(self._probe_id)
        if probe is None:
            return None
        return self.entity_description.value_fn(probe)

    @property
    def available(self) -> bool:
        if not self.coordinator.probe_is_fresh(self._probe_id):
            return False
        probe = self.coordinator.probe(self._probe_id)
        if probe is None:
            return False
        if self.entity_description.key != "battery" and probe.get("docked"):
            return False
        return True


class MeatMeetBaseAmbientAverageSensor(
    CoordinatorEntity[MeatMeetCoordinator], SensorEntity
):
    """Average ambient temperature across active (undocked) probes."""

    _attr_has_entity_name = True
    _attr_name = "Ambient Average"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_ambient_average"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    @property
    def native_value(self) -> float | None:
        return self.coordinator.ambient_average

    @property
    def available(self) -> bool:
        return self.coordinator.ambient_average is not None


class MeatMeetBaseBatterySensor(CoordinatorEntity[MeatMeetCoordinator], SensorEntity):
    """Diagnostic battery percentage for the X Pro base station."""

    _attr_has_entity_name = True
    _attr_name = "Battery"
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_base_battery"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    @property
    def native_value(self) -> int | None:
        if not self.available:
            return None
        return self.coordinator.data.get("base_battery")

    @property
    def available(self) -> bool:
        return (
            self.coordinator.connected
            and self.coordinator.data.get("base_battery") is not None
        )


class MeatMeetRssiSensor(CoordinatorEntity[MeatMeetCoordinator], SensorEntity):
    """Diagnostic RSSI from the latest Bluetooth advertisement."""

    _attr_has_entity_name = True
    _attr_name = "Signal strength"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_rssi"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    @property
    def native_value(self) -> int | None:
        info = async_last_service_info(self.hass, self.coordinator.address, connectable=True)
        return info.rssi if info else None

    @property
    def available(self) -> bool:
        return True
