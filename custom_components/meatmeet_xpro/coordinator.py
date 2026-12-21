from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_STALE_SECONDS,
    DOMAIN,
    NOTIFY_CHAR_UUID,
    STATUS_USB,
)
from .protocol import ProbeReading, StatusPacket, parse_packet

_LOGGER = logging.getLogger(__name__)


class MeatMeetCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Own the single BLE connection and expose decoded X Pro state."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.address = entry.data[CONF_ADDRESS].upper()

        self._state: dict[str, Any] = {
            "probes": {},
            "base_usb_power": None,
            "status_packets": {},
            "gatt_characteristics": [],
            "last_frame": None,
            "last_raw_telemetry": None,
            "connected": False,
        }
        self._client: BleakClientWithServiceCache | None = None
        self._connection_task: asyncio.Task | None = None
        self._stale_unsub = None
        self._stopped = False
        self._disconnect_event = asyncio.Event()

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.address}",
            update_method=None,
            config_entry=entry,
        )
        self.async_set_updated_data(self._state)

    @property
    def connected(self) -> bool:
        """Return True while a live BLE connection is held."""
        return self._client is not None and self._client.is_connected

    def probe_is_fresh(self, probe_id: str) -> bool:
        """Return whether telemetry for a specific probe arrived recently."""
        probe = self._state["probes"].get(probe_id)
        if probe is None:
            return False
        return dt_util.utcnow() - probe["last_seen"] <= timedelta(
            seconds=DEFAULT_STALE_SECONDS
        )

    @property
    def data_is_fresh(self) -> bool:
        """Return whether at least one probe has fresh telemetry."""
        return any(
            self.probe_is_fresh(probe_id) for probe_id in self._state["probes"]
        )

    @property
    def available(self) -> bool:
        """Return whether the X Pro has a fresh telemetry frame."""
        return self.data_is_fresh

    @property
    def probe_ids(self) -> set[str]:
        """Return identifiers for probes seen since startup."""
        return set(self._state["probes"])

    def probe(self, probe_id: str) -> dict[str, Any] | None:
        """Return the latest state for a probe."""
        return self._state["probes"].get(probe_id)

    async def async_start(self) -> None:
        self._stopped = False
        self._connection_task = asyncio.create_task(
            self._connection_loop(),
            name=f"meatmeet_xpro_{self.address}",
        )

    async def async_stop(self) -> None:
        self._stopped = True
        self._cancel_stale_timer()

        if self._connection_task is not None:
            self._connection_task.cancel()
            try:
                await self._connection_task
            except asyncio.CancelledError:
                pass
            self._connection_task = None

        await self._disconnect()

    async def _connection_loop(self) -> None:
        while not self._stopped:
            try:
                await self._connect_once()
                self._disconnect_event.clear()
                await self._disconnect_event.wait()
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("MeatMeet connection error: %s", err)

            await self._disconnect()
            if not self._stopped:
                await asyncio.sleep(5)

    async def _connect_once(self) -> None:
        device = bluetooth.async_ble_device_from_address(
            self.hass,
            self.address,
            connectable=True,
        )
        if device is None:
            raise RuntimeError(f"Bluetooth device {self.address} not available")

        client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            self.address,
            disconnected_callback=self._disconnected_callback,
        )
        self._client = client

        self._state["gatt_characteristics"] = [
            {
                "service": service.uuid,
                "characteristic": char.uuid,
                "properties": list(char.properties),
            }
            for service in client.services
            for char in service.characteristics
        ]

        await client.start_notify(NOTIFY_CHAR_UUID, self._notification_handler)
        self._state["connected"] = True
        self.async_set_updated_data(self._state)
        _LOGGER.debug("Connected to MeatMeet X Pro %s", self.address)

    async def _disconnect(self) -> None:
        client = self._client
        self._client = None

        if client is not None:
            try:
                if client.is_connected:
                    await client.stop_notify(NOTIFY_CHAR_UUID)
            except Exception:  # noqa: BLE001
                pass
            try:
                await client.disconnect()
            except Exception:  # noqa: BLE001
                pass

        if self._state["connected"]:
            self._state["connected"] = False
            self.async_set_updated_data(self._state)

    def _disconnected_callback(self, *_args: Any) -> None:
        self.hass.loop.call_soon_threadsafe(self._disconnect_event.set)

    @callback
    def _notification_handler(self, _sender: Any, data: bytearray) -> None:
        parsed = parse_packet(bytes(data))
        if parsed is None:
            return

        now = dt_util.utcnow()

        if isinstance(parsed, ProbeReading):
            self._state["last_frame"] = now
            self._state["last_raw_telemetry"] = parsed.raw_hex
            self._state["probes"][parsed.probe_id] = {
                "number": parsed.number,
                "internals": parsed.internals,
                "ambient": parsed.ambient,
                "battery": parsed.battery,
                "last_seen": now,
            }
            self._schedule_stale_check()

        elif isinstance(parsed, StatusPacket):
            self._state["status_packets"][f"0x{parsed.command:02x}"] = parsed.payload
            if parsed.command == STATUS_USB:
                self._state["base_usb_power"] = bool(parsed.payload)

        self.async_set_updated_data(self._state)

    @callback
    def _schedule_stale_check(self) -> None:
        self._cancel_stale_timer()
        now = dt_util.utcnow()
        stale_delta = timedelta(seconds=DEFAULT_STALE_SECONDS)
        next_expiry = min(
            (
                probe["last_seen"] + stale_delta
                for probe in self._state["probes"].values()
                if now - probe["last_seen"] <= stale_delta
            ),
            default=None,
        )
        if next_expiry is None:
            return

        delay = max(0.5, (next_expiry - now).total_seconds())
        self._stale_unsub = async_call_later(
            self.hass,
            delay,
            self._async_readings_aged_out,
        )

    @callback
    def _cancel_stale_timer(self) -> None:
        if self._stale_unsub is not None:
            self._stale_unsub()
            self._stale_unsub = None

    @callback
    def _async_readings_aged_out(self, _now: Any) -> None:
        self._stale_unsub = None
        _LOGGER.debug(
            "Checking for stale telemetry from MeatMeet X Pro %s",
            self.address,
        )
        self.async_update_listeners()
        self._schedule_stale_check()
