# MeatMeet X Pro — Home Assistant

A community Home Assistant integration for the **MeatMeet X Pro (ME-BOXS01)** Bluetooth/Wi-Fi meat thermometer.
Upfront, I am not a coder at all and this was 100% vibe coded with reference to existing repos. I welcome improvements, suggestions, PRs, and forks.

The integration communicates with the X Pro locally over Bluetooth. No MeatMeet cloud account or app login is required. Home Assistant can use a local Bluetooth adapter or an ESPHome Bluetooth Proxy. Because the integration holds an active connection, your Bluetooth Proxy needs active connections enabled and this device will use one connection slot while connected. The X Pro only allows one active Bluetooth connection at a time, so close the MeatMeet phone app while using Home Assistant.

> **Status:** The X Pro BLE protocol was reverse-engineered from real device captures on a single unit. Future hardware or firmware revisions may behave differently.

## Screenshots

| Base Device | Probe Device |
| :---: | :---: |
| ![MeatMeet X Pro base](docs/images/Base.png) | ![MeatMeet X Pro probe](docs/images/Probe.png) |

## Supported hardware

This integration targets the **MeatMeet X Pro / ME-BOXS01** base and its **ME-TEMP02** probes. The X Pro is a dual-probe thermometer; each probe reports five internal temperature sensors plus one ambient sensor. Manufacturer documentation describes one-second probe-to-base temperature transmission ([MeatMeet X Pro manual](https://manuals.plus/asin/B0FPCMSNJC.pdf)).

It does **not** use the same BLE protocol as the MeatMeet S Pro integration by Adirael. The S Pro project was helpful as a protocol reference, but the X Pro uses a different GATT service and packet layout.

## Installation

### Home Assistant Marketplace / HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=netcsk&repository=meatmeet-x-pro-ha&category=integration)

1. Click the badge above, or open **Settings → Marketplace** (HA 2026.11+) / **HACS** (HA 2026.10 and earlier) in Home Assistant.
2. Search for **MeatMeet X Pro**, select **Download**, restart Home Assistant when prompted, and install the integration.

Once installed and restarted, the thermometer is auto-discovered when powered on and within Bluetooth range under **Settings → Devices & services**.

### Manual

Copy `custom_components/meatmeet_xpro/` into your Home Assistant `config/custom_components/` directory and restart Home Assistant.
Device discovery should occur automatically when powered on and within Bluetooth range under **Settings → Devices & services**. If not, select **+ Add integration → MeatMeet X Pro**.

## Setup

The integration supports Bluetooth auto-discovery. When the X Pro is powered on and visible to Home Assistant, it appears under **Settings → Devices & services**.

Manual setup is also available from **Settings → Devices & services → Add integration → MeatMeet X Pro** by entering the Bluetooth MAC address of the X Pro base.

The base permits only one active Bluetooth connection, so close the MeatMeet mobile app while Home Assistant is connected. The Bluetooth icon on the base flashes while waiting for a connection.

## Entities

### Probe devices

Each X Pro probe discovered by the base gets its own Home Assistant device linked to the base:

| Entity | Type | Description |
|---|---|---|
| Tip Temperature | Sensor | First internal sensor in the probe tip |
| Internal Temperature 2 | Sensor | Second internal sensor |
| Internal Temperature 3 | Sensor | Third internal sensor |
| Internal Temperature 4 | Sensor | Fourth internal sensor |
| Handle Temperature | Sensor | Fifth internal sensor at the handle side |
| Minimum Internal Temperature | Sensor | Lowest reading across the five internal sensors |
| Ambient Temperature | Sensor | Probe ambient/grill temperature |
| Target Temperature | Number | Two-way probe target temperature synced with the base (follows Home Assistant's configured temperature unit) |
| Battery | Sensor | Probe battery percentage (diagnostic) |
| Docked | Binary sensor | `On` when the probe is seated in the base slot, `Off` when removed (diagnostic) |

* **Docked behavior:** When a probe is seated in the base slot (**Docked** = `On`), its seven temperature sensors become `Unavailable` (matching `OFF` on the physical base display) so room/slot temperatures do not pollute cook graphs or automations. **Battery** and **Target Temperature** remain available while docked.
* **Stale timeout:** Probe entities become `Unavailable` if no telemetry arrives for that probe within 60 seconds.

### Base device (`MeatMeet X Pro`)

| Entity | Type | Description |
|---|---|---|
| Ambient Average | Sensor | Average ambient temperature across active (undocked) probes—reports the single active probe when one is out of the dock, averages both when two are out, and becomes `Unavailable` when all probes are docked or disconnected |
| Battery | Sensor | Base station battery percentage; becomes `Unavailable` when disconnected (diagnostic) |
| Connected | Binary sensor | Live BLE connection state (diagnostic) |
| USB Power | Binary sensor | Whether USB power is connected to the base; becomes `Unavailable` when disconnected (diagnostic) |
| Display unit | Select | Syncs the base screen between `°F` and `°C` without overriding the base's existing setting on connect (configuration) |
| Keep awake | Switch | Sends periodic heartbeats every 15 seconds to prevent the 30-minute idle auto-shutoff; on by default (configuration) |
| Sleep when all probes docked | Switch | Pauses keep-alive heartbeats while all known probes are in the base slots so the base can sleep and save battery, resuming automatically when a probe is removed; on by default (configuration) |
| Signal strength | Sensor | Latest Bluetooth RSSI; disabled by default (diagnostic) |

### Polling and keep-alive

Probe temperatures are pushed automatically over BLE every second. Every 15 seconds (when **Keep awake** is enabled and probes are not all docked), Home Assistant sends a heartbeat (`03 00`) and polls base battery (`06 00`) and USB power (`07 00`).

## Known limitations

* **Target temperature °C/°F rounding:** Over BLE, the X Pro exchanges target temperatures in hundredths of a degree Celsius (`uint16 LE / 100`), while the physical dock firmware stores targets internally in whole degrees Celsius. As a result, setting a Fahrenheit target on the physical dock (such as `127 °F`) transmits the nearest whole Celsius value (`53.00 °C`), which Home Assistant displays as `127.4 °F`. Conversely, setting an exact Fahrenheit target in Home Assistant (such as `141.0 °F` / `60.56 °C`) updates Home Assistant accurately, while the physical dock screen may display the rounded/truncated whole-Celsius equivalent (`140 °F`).
* **Dock sleep when charging:** When the base is plugged into USB-C with both probes seated in the slots, the base firmware intentionally enters sleep/charge mode and drops Bluetooth until a probe is removed or the base is woken.
* **Dynamic probe discovery:** Probe devices are created dynamically using the probe number and MAC identifier reported by the base rather than hardcoded addresses, so replacement probes work automatically.
* **Protocol scope:** Only the X Pro BLE service (`0000f5a0-...`) is supported.

## Troubleshooting

### The integration cannot find the X Pro

Make sure the X Pro base is powered on and within Bluetooth range. If it is connected to the MeatMeet mobile app, close the app completely because the base only accepts one active BLE connection.

If using an ESPHome Bluetooth Proxy, confirm that `active: true` is enabled under `bluetooth_proxy:` and that Home Assistant sees other nearby Bluetooth devices.

### Temperatures stop updating

Check the **Connected** and **Docked** diagnostic sensors along with **Signal strength**. Temperature sensors intentionally go `Unavailable` when a probe is docked in the base slot or when no packets arrive for 60 seconds.

### Opening a GitHub issue

Please include your Home Assistant version, integration version, whether you use a local Bluetooth adapter or ESPHome Bluetooth Proxy, and the downloaded **Settings → Devices & services → MeatMeet X Pro → Download diagnostics** file. Bluetooth MAC addresses are automatically redacted in diagnostics.

## Development

The BLE parser is separated from Home Assistant connection handling so packet decoding can be unit-tested without physical hardware.

Protocol notes and observed packet layouts are documented in [`docs/protocol.md`](docs/protocol.md).

Run the protocol tests with:

```bash
pytest -q
```

## Credits

- [Adirael — ha-meatmeet](https://github.com/Adirael/ha-meatmeet): S Pro Home Assistant integration and useful BLE implementation patterns.
- [makerwolf — Meatmeet-S-Pro-ESPhome](https://github.com/makerwolf/Meatmeet-S-Pro-ESPhome): S Pro protocol reference.

