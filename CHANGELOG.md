# Changelog
## What's Changed in 0.6.0

### Bug Fixes
* **Per-probe availability tracking:** Track telemetry staleness independently for each probe so a disconnected or powered-off probe properly transitions to `Unavailable` even while another probe continues reporting.
* **Manual setup deduplication:** Normalize manually entered Bluetooth MAC addresses to uppercase before checking unique IDs to prevent duplicate devices alongside Bluetooth auto-discovery.
* **Unified base device registry:** Link the base `Signal strength` (RSSI) sensor to the base Bluetooth connection so all base diagnostic entities stay grouped under a single device.
* **Code cleanup:** Remove unused `async_setup` boilerplate and dead discovery helpers.

### Diagnostics & Protocol Research
* **Expanded diagnostics output:** Include raw telemetry frame hex bytes, observed short status command payloads (such as `0x86` and `0x82`), and discovered GATT service and characteristic UUIDs in downloadable diagnostics to help decode base battery percentage and keep-alive commands.

### HACS & Home Assistant Marketplace Readiness
* **Manifest & HACS metadata:** Add `codeowners`, `documentation`, and `issue_tracker` to `manifest.json`, remove the invalid `filename` key from `hacs.json`, and set the minimum Home Assistant version to `2026.3.0` for local brand icon support.
* **CI validation & documentation:** Add `hassfest` and `HACS` GitHub Actions workflows and update `README.md` for catalog validation.


## 0.5.0



* Documentation cleanup prep for public repo
* Add Bluetooth auto-discovery.
* Remove the developer's sample Bluetooth address from the public config flow.
* Add proper stale-reading notifications so entities really become unavailable after telemetry stops.
* Add Connected and RSSI diagnostics.
* Add downloadable diagnostics support.
* Use Home Assistant config-entry runtime data and unload cleanup patterns.
* Add sensor state classes, device classes, and display precision.
* Expand protocol tests and document X Pro limitations.

