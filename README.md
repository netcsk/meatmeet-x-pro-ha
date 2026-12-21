# MeatMeet X Pro — Home Assistant

![MeatMeet X Pro](custom_components/meatmeet_xpro/brand/icon.png)

A community Home Assistant integration for the **MeatMeet X Pro (ME-BOXS01)** Bluetooth/Wi-Fi meat thermometer.
Upfront, I am not a coder at all and this was 100% vibe coded with reference to existing repos. I welcome improvements, suggestions, PRs, and forks.

The integration reads the X Pro locally over Bluetooth. No MeatMeet cloud account or app login required. Home Assistant can use a local Bluetooth adapter or an ESPHome Bluetooth Proxy. It requires an active connection, so your proxy needs to be set up as active and this will use one of its slots while in use. The X Pro can only connect to one device at a time, so if using with this integration, close the MeatMeet phone app.

> **Status:** Beta / community integration. The X Pro BLE protocol was reverse-engineered from real device captures on my single example. Hardware/firmware revisions may behave differently in the future.

## Supported hardware

This integration targets the **MeatMeet X Pro / ME-BOXS01** base and its **ME-TEMP02** probes. The X Pro is a dual-probe design; each probe reports five internal temperature sensors plus one ambient sensor. The manufacturer documentation describes one-second probe/base temperature transmission. [MeatMeet X Pro manual](https://manuals.plus/asin/B0FPCMSNJC.pdf)

It is **not** the same BLE protocol as the MeatMeet S Pro integration by Adirael. The S Pro project was useful as a protocol reference, but the X Pro packet layout is different.

## Installation

### Home Assistant Marketplace (HA 2026.11+) or HACS

1. **Home Assistant 2026.11+:** Open **Settings → Marketplace → Add from link** and paste `https://github.com/netcsk/meatmeet-x-pro-ha`.
2. **HACS (HA 2026.10 and earlier):** Open **HACS → ⋮ → Custom repositories**, add `https://github.com/netcsk/meatmeet-x-pro-ha` with category **Integration**, install **MeatMeet X Pro**, and restart Home Assistant.

Once installed, the thermometer is auto-discovered when turned on and within Bluetooth range under **Settings → Devices & services**.

### Manual

Copy `custom_components/meatmeet_xpro/` into your Home Assistant `config/custom_components/` directory and restart Home Assistant.
Device discovery should occur automatically when turned on and within Bluetooth range under **Settings → Devices & services**. If not, select **+ Add integration → MeatMeet X Pro**.

## Setup

The integration supports Bluetooth auto-discovery. When the X Pro is powered on and visible to Home Assistant, it should appear under **Settings → Devices & services**.

Manual setup is also available from **Settings → Devices & services → Add integration → MeatMeet X Pro** by entering the Bluetooth address of the X Pro base.

The base permits only one active Bluetooth connection, so close the MeatMeet phone app while Home Assistant is connected. The device Bluetooth icon should be flashing during setup or connection to this integration.

## Entities

Each X Pro probe discovered by the base gets its own Home Assistant device with:

| Entity | Description |
|---|---|
| Tip Temperature | The first internal sensor in the probe tip |
| Internal Temperature 2 | Second internal sensor |
| Internal Temperature 3 | Third internal sensor |
| Internal Temperature 4 | Fourth internal sensor |
| Handle Temperature | Fifth internal sensor at the handle side |
| Minimum Internal Temperature | Minimum of the five internal sensors |
| Ambient Temperature | Probe ambient/grill temperature |
| Battery | Probe battery level (diagnostic) |

The X Pro base provides:

| Entity | Description |
|---|---|
| Battery | Base station battery percentage (diagnostic) |
| Connected | Live BLE connection state (diagnostic) |
| USB Power | Whether base USB power is present (diagnostic) |
| Keep awake | Sends periodic session heartbeats to prevent the 30-minute idle shutoff (configuration, on by default) |
| Signal strength | Latest Bluetooth RSSI; disabled by default (diagnostic) |

Temperature entities become unavailable when no probe telemetry has arrived for 15 seconds. This prevents a disconnected or silent probe from leaving an old temperature looking current.

### Keep awake and polling

Probe temperatures are pushed automatically over BLE every second, while base battery (`0x86`) and USB power (`0x87`) are polled alongside a session heartbeat every 15 seconds when **Keep awake** is enabled. Turn **Keep awake** off if you want the base to auto-shutoff after 30 minutes of inactivity.

## Known limitations

- When the base is powered on, both probes continue transmitting telemetry even while docked in the base slot (unless both probes are docked and the base enters sleep mode).
- Probe target temperatures are visible/usable on the physical X Pro, but the reverse-engineered BLE interface used by this integration is currently read-only; the integration cannot set those targets.
- Probe names are based on the probe number reported by the base. The integration does not assume specific probe MAC/IDs, so different X Pro kits can be used.
- Only the X Pro BLE service/protocol is supported.

## Troubleshooting

### The integration cannot find the X Pro

Make sure the X Pro base is powered on and within Bluetooth range. If it is already connected to the MeatMeet mobile app, close the app because the base supports one active BLE connection.

For a Bluetooth Proxy, confirm that BLE scanning and the active proxy are enabled and that Home Assistant sees other nearby Bluetooth devices.

### Temperatures stop updating

Check the **Connected** diagnostic sensor and **Signal strength** entity. The X Pro normally sends telemetry frequently; a sudden transition to unavailable generally means the BLE connection, probe-to-base radio link, or sleep state has been triggered.

### Opening a GitHub issue

Please include your Home Assistant version, integration version, whether you use a local adapter or Bluetooth Proxy, and the downloaded **Settings → Devices & services → MeatMeet X Pro → Download diagnostics** information. Do not post your Bluetooth address publicly.

## Development

The BLE parser is intentionally separated from connection handling so packet decoding can be unit-tested without the physical thermometer.

Protocol notes and observed packet layouts are in [`docs/protocol.md`](docs/protocol.md).

Run the protocol tests with:

```bash
pytest -q
```

## Credits

- [Adirael — ha-meatmeet](https://github.com/Adirael/ha-meatmeet): S Pro Home Assistant integration and useful BLE implementation patterns.
- [makerwolf — Meatmeet-S-Pro-ESPhome](https://github.com/makerwolf/Meatmeet-S-Pro-ESPhome): S Pro protocol reference.

