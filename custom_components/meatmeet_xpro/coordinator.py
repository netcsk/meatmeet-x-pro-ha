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
    CMD_HEARTBEAT,
    CMD_POLL_BASE_BATTERY,
    CMD_POLL_USB_POWER,
    CMD_SESSION_ACTIVE,
    DEFAULT_KEEPALIVE_SECONDS,
    DEFAULT_STALE_SECONDS,
    DOMAIN,
    NOTIFY_CHAR_UUID,
    STATUS_BASE_BATTERY,
    STATUS_USB,
    WRITE_CHAR_UUID,
)
from .protocol import ProbeReading, StatusPacket, parse_packet

_LOGGER = logging.getLogger(__name__)


class MeatMeetCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Own the single BLE connection and expose decoded X Pro state."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.address = entry.data[CONF_ADDRESS].upper()
        self.keep_alive: bool = True
        self.sleep_when_docked: bool = True

        self._state: dict[str, Any] = {
            "probes": {},
            "base_battery": None,
            "base_usb_power": None,
            "status_packets": {},
            "gatt_characteristics": [],
            "last_frame": None,
            "last_raw_telemetry": None,
            "connected": False,
        }
        self._client: BleakClientWithServiceCache | None = None
        self._connection_task: asyncio.Task | None = None
        self._keepalive_task: asyncio.Task | None = None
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

    @property
    def all_probes_docked(self) -> bool:
        """Return True when at least one probe is known and all known probes are docked."""
        probes = self._state["probes"]
        return bool(probes) and all(
            probe.get("docked", False) for probe in probes.values()
        )

    @property
    def should_keep_alive(self) -> bool:
        """Return True when periodic keep-alive writes should actively run."""
        if not self.keep_alive:
            return False
        if self.sleep_when_docked and self.all_probes_docked:
            return False
        return True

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

    async def async_set_keep_alive(self, enabled: bool) -> None:
        """Enable or disable periodic keep-alive writes to the X Pro base."""
        self.keep_alive = enabled
        if self.should_keep_alive and self.connected:
            await self._async_send_session_poll(
                include_session_start=True,
                include_heartbeat=True,
            )
        self.async_set_updated_data(self._state)

    async def async_set_sleep_when_docked(self, enabled: bool) -> None:
        """Enable or disable pausing keep-alive writes when all probes are docked."""
        was_active = self.should_keep_alive
        self.sleep_when_docked = enabled
        if not was_active and self.should_keep_alive and self.connected:
            await self._async_send_session_poll(
                include_session_start=True,
                include_heartbeat=True,
            )
        self.async_set_updated_data(self._state)

    async def async_start(self) -> None:
        self._stopped = False
        self._connection_task = asyncio.create_task(
            self._connection_loop(),
            name=f"meatmeet_xpro_{self.address}",
        )

    async def async_stop(self) -> None:
        self._stopped = True
        self._cancel_stale_timer()
        await self._stop_keepalive_task()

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

            await self._stop_keepalive_task()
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

        await self._async_send_session_poll(
            include_session_start=self.should_keep_alive,
            include_heartbeat=self.should_keep_alive,
        )
        self._keepalive_task = asyncio.create_task(
            self._keepalive_loop(),
            name=f"meatmeet_xpro_keepalive_{self.address}",
        )

    async def _keepalive_loop(self) -> None:
        """Periodically keep the base awake and poll base battery/USB status."""
        while not self._stopped and self.connected:
            await asyncio.sleep(DEFAULT_KEEPALIVE_SECONDS)
            if not self.connected or not self.should_keep_alive:
                continue
            await self._async_send_session_poll(
                include_session_start=False,
                include_heartbeat=True,
            )

    async def _stop_keepalive_task(self) -> None:
        if self._keepalive_task is not None:
            self._keepalive_task.cancel()
            try:
                await self._keepalive_task
            except asyncio.CancelledError:
                pass
            self._keepalive_task = None

    async def _async_send_session_poll(
        self, include_session_start: bool, include_heartbeat: bool = True
    ) -> None:
        """Write heartbeat and base status queries to WRITE_CHAR_UUID."""
        commands: list[bytes] = []
        if include_session_start:
            commands.append(CMD_SESSION_ACTIVE)
        if include_heartbeat:
            commands.append(CMD_HEARTBEAT)
        commands.extend(
            [
                CMD_POLL_BASE_BATTERY,
                CMD_POLL_USB_POWER,
            ]
        )

        for cmd in commands:
            if not self.connected or self._client is None:
                return
            try:
                await self._client.write_gatt_char(WRITE_CHAR_UUID, cmd, response=True)
                await asyncio.sleep(0.15)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug(
                    "MeatMeet write %s failed on %s: %s",
                    cmd.hex(" "),
                    self.address,
                    err,
                )
                return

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
            was_active = self.should_keep_alive
            self._state["last_frame"] = now
            self._state["last_raw_telemetry"] = parsed.raw_hex
            self._state["probes"][parsed.probe_id] = {
                "number": parsed.number,
                "internals": parsed.internals,
                "ambient": parsed.ambient,
                "battery": parsed.battery,
                "docked": parsed.docked,
                "last_seen": now,
                "raw_hex": parsed.raw_hex,
            }
            self._schedule_stale_check()

            # Re-activate the base session immediately when a probe is removed from the dock.
            if not was_active and self.should_keep_alive and self.connected:
                self.hass.async_create_task(
                    self._async_send_session_poll(
                        include_session_start=True,
                        include_heartbeat=True,
                    )
                )

        elif isinstance(parsed, StatusPacket):
            self._state["status_packets"][f"0x{parsed.command:02x}"] = parsed.payload
            if parsed.command == STATUS_BASE_BATTERY:
                self._state["base_battery"] = min(100, max(0, parsed.payload))
            elif parsed.command == STATUS_USB:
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
