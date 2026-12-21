from __future__ import annotations

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeatMeetConfigEntry
from .const import DOMAIN
from .coordinator import MeatMeetCoordinator


async def async_setup_entry(
    hass, entry: MeatMeetConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up X Pro probe target temperature controls."""
    coordinator = entry.runtime_data
    known_probe_ids: set[str] = set()

    def add_new_probes() -> None:
        new_ids = coordinator.probe_ids - known_probe_ids
        if not new_ids:
            return
        known_probe_ids.update(new_ids)
        async_add_entities(
            MeatMeetTargetTemperatureNumber(coordinator, probe_id)
            for probe_id in sorted(new_ids)
        )

    add_new_probes()
    entry.async_on_unload(coordinator.async_add_listener(add_new_probes))


class MeatMeetTargetTemperatureNumber(
    CoordinatorEntity[MeatMeetCoordinator], NumberEntity
):
    """Target internal temperature setting for a single X Pro probe."""

    _attr_has_entity_name = True
    _attr_name = "Target Temperature"
    _attr_icon = "mdi:thermometer-check"
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = 0.0
    _attr_native_max_value = 300.0
    _attr_native_step = 0.5
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: MeatMeetCoordinator, probe_id: str) -> None:
        super().__init__(coordinator)
        self._probe_id = probe_id
        self._attr_unique_id = f"{probe_id.replace(':', '')}_target_temperature"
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
    def native_value(self) -> float | None:
        return self.coordinator.target_temperature(self._probe_id)

    @property
    def available(self) -> bool:
        return self.coordinator.probe_is_fresh(self._probe_id)

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_target_temperature(self._probe_id, value)
