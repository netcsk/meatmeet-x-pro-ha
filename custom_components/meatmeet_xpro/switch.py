from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeatMeetConfigEntry
from .const import BASE_NAME, DOMAIN
from .coordinator import MeatMeetCoordinator


async def async_setup_entry(
    hass, entry: MeatMeetConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up X Pro switches."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            MeatMeetKeepAliveSwitch(coordinator),
            MeatMeetSleepWhenDockedSwitch(coordinator),
        ]
    )


class MeatMeetKeepAliveSwitch(
    CoordinatorEntity[MeatMeetCoordinator], SwitchEntity, RestoreEntity
):
    """Switch to prevent the X Pro base from auto-shutting off after 30 minutes."""

    _attr_has_entity_name = True
    _attr_name = "Keep awake"
    _attr_icon = "mdi:sleep-off"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_keep_awake"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    async def async_added_to_hass(self) -> None:
        """Restore previous keep-awake preference on startup."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            await self.coordinator.async_set_keep_alive(last_state.state == STATE_ON)

    @property
    def is_on(self) -> bool:
        return self.coordinator.keep_alive

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_keep_alive(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_keep_alive(False)


class MeatMeetSleepWhenDockedSwitch(
    CoordinatorEntity[MeatMeetCoordinator], SwitchEntity, RestoreEntity
):
    """Switch to pause keep-alive writes when all probes are in the base dock."""

    _attr_has_entity_name = True
    _attr_name = "Sleep when all probes docked"
    _attr_icon = "mdi:sleep"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: MeatMeetCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_sleep_when_docked"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=BASE_NAME,
            manufacturer="MeatMeet",
            model="X Pro Base",
        )

    async def async_added_to_hass(self) -> None:
        """Restore previous sleep-when-docked preference on startup."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            await self.coordinator.async_set_sleep_when_docked(
                last_state.state == STATE_ON
            )

    @property
    def is_on(self) -> bool:
        return self.coordinator.sleep_when_docked

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_sleep_when_docked(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_sleep_when_docked(False)
