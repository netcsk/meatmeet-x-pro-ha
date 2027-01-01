# Changelog
## 0.7.6

* **Regression fix (`0.7.5`):** Restore ambient temperature decoding (`data[13]`) in `protocol.py` to an unsigned byte (`0–255 °C`) so ambient readings above 127 °C (260.6 °F) report accurately instead of wrapping to negative values, while keeping the 5 internal temperature channels signed (`int16`).
* Update `test_sub_freezing_probe_temperatures` in `tests/test_protocol.py` to verify negative Celsius internal readings alongside high positive unsigned ambient temperatures (`200 °C`).

## 0.7.5

* Decode probe internal and ambient temperatures as signed integers in `protocol.py` so sub-freezing readings (< 32 °F / 0 °C) report accurately instead of wrapping to ~654 °C (~1209 °F).
* Add unit test coverage in `tests/test_protocol.py` for negative Celsius / sub-32 °F telemetry packets.

## 0.7.4

* Clear the base **Ambient Average** sensor immediately (`Unavailable`) when the base station disconnects, rather than waiting for the 60-second probe staleness timeout.
* Update `README.md` installation instructions and add a My Home Assistant badge for direct Home Assistant Marketplace / HACS installation.
* Add unit test coverage verifying `ambient_average` clears on disconnect.

* ## 0.7.3

* Redact probe MAC addresses in downloadable diagnostics (`probes`, `target_temps`, `raw_hex`, and `last_raw_telemetry`) alongside the base Bluetooth address.

## 0.7.2

* Fix manual config flow Bluetooth MAC address validation (`str` + regex instead of nonexistent `cv.mac`) and display an `invalid_mac` form error when malformed.
* Add automated `pytest` unit tests and a GitHub Actions workflow covering config flow validation, coordinator state, and packet parsing.

## 0.7.1

Minor release to update the brand icons to meet HACS requirements.

## 0.7.0

* **Base station battery & USB polling:** Add base **Battery** diagnostic sensor (`0x86`) and actively poll base battery (`06 00`) and **USB Power** (`07 00`) over BLE. Both sensors become `Unavailable` when the base disconnects.
* **Prevent 30-minute auto-shutoff (dock-aware):** Add **Keep awake** and **Sleep when all probes docked** configuration switches (both enabled by default) to send periodic session heartbeats (`03 00`) while probes are in use and allow the base to sleep when all probes are docked.
* **Preserve base °F / °C display unit:** Stop overwriting the base's temperature unit on connect and add a two-way **Display unit** (`°F` / `°C`) configuration select entity (`03 01 00` / `03 01 01`).
* **Two-way probe target temperatures:** Add a **Target Temperature** number entity (`0x29` / `0xA9`) on each probe that syncs bidirectionally with the physical base and follows Home Assistant's configured temperature unit. See README Known limitations if using `°F`.
* **Probe docked detection:** Decode the probe dock flag (byte 27) into a **Docked** diagnostic binary sensor and mark probe temperature sensors `Unavailable` while docked in the base slot.
* **Base Ambient Average sensor:** Add an **Ambient Average** temperature sensor on the base device that reports the active probe's ambient temperature when one probe is in use, averages both when two are in use, and becomes `Unavailable` when all probes are docked or disconnected.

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
