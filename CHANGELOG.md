# Changelog

## 0.7.0

* Add base station **Battery** diagnostic sensor (`0x86` status response).
* Add **Keep awake** configuration switch (enabled by default) and periodic BLE session/heartbeat writes (`03 01 01` / `03 00`) on `0000f5a1` to prevent the 30-minute idle auto-shutoff.
* Actively poll base **Battery** (`06 00`) and **USB Power** (`07 00`) status over BLE.
* Support 5-byte solicited status replies alongside 6-byte CRC-checked status frames.

## 0.6.0

* Track probe telemetry staleness per probe so a single offline probe becomes unavailable independently.
* Normalize manual MAC address entries to uppercase to prevent duplicate config entries.
* Link the base `Signal strength` entity to the base Bluetooth device connection.
* Expand downloadable diagnostics with raw telemetry hex, status packet payloads, and GATT characteristics.
* Add `hassfest` and `HACS` GitHub Actions workflows and complete HACS catalog metadata.

## 0.5.0

* Documentation cleanup prep for public repo.
* Add Bluetooth auto-discovery.
* Remove the developer's sample Bluetooth address from the public config flow.
* Add proper stale-reading notifications so entities really become unavailable after telemetry stops.
* Add Connected and RSSI diagnostics.
* Add downloadable diagnostics support.
* Use Home Assistant config-entry runtime data and unload cleanup patterns.
* Add sensor state classes, device classes, and display precision.
* Expand protocol tests and document X Pro limitations.
