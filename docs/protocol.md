# MeatMeet X Pro protocol notes

These values are based on captures from a MeatMeet X Pro base (`ME_BOXS01` / `ME-BOXS01`), not assumed from the S Pro implementation.

## BLE

- Base model: `ME-BOXS01`
- Service: `0000f5a0-0000-1000-8000-00805f9b34fb`
- Notification characteristic: `0000f5a1-0000-1000-8000-00805f9b34fb`
- Normal telemetry begins `4D 45 A6 31`
- The integration subscribes to notifications; it does not poll the X Pro.

The integration connects through Home Assistant's Bluetooth stack, so an ESPHome Bluetooth Proxy can provide the remote radio.

## Normal telemetry

| Bytes | Meaning |
|---|---|
| 0-1 | `ME` |
| 2-3 | `A6 31` |
| 4 | Probe number |
| 5-10 | Six-byte probe identifier |
| 11-12 | Internal sensor 1, uint16 LE / 100 °C |
| 13 | Ambient temperature, integer °C |
| 14 | Unknown/reserved |
| 15 | Probe battery, percent |
| 16-17 | Internal sensor 2 |
| 18-19 | Internal sensor 3 |
| 20-21 | Internal sensor 4 |
| 22-23 | Internal sensor 5 |

Sensor ordering currently confirmed by controlled testing:

1. Tip
2. Internal 2
3. Internal 3
4. Internal 4
5. Handle-side sensor

The manufacturer lists five internal sensors and one ambient sensor in the X Pro probe specification, but the BLE offsets above are based on packet captures rather than the published manual. urlMeatMeet X Pro manualhttps://manuals.plus/asin/B0FPCMSNJC.pdf

## Short status frames

Observed six-byte packets use:

`ME <command> 01 <payload> <CRC8>`

CRC is CRC-8 polynomial `0x07`, initial value 0, no reflection.

### Command `0x87`

Observed:

- `4D 45 87 01 01 E6` when base USB power was present
- `4D 45 87 01 00 E1` when base USB power was absent

The integration exposes this as **USB Power**. It is deliberately not called "charging" because the captures establish USB/base power, not probe charging state.

### Other status commands

`0x86` has been observed repeatedly, and `0x82` has been observed once, but their meanings are not established. They are currently ignored.

## Reverse-engineering cautions

The S Pro projects use related BLE characteristics and similar temperature layouts, but their frame structure must not be copied into X Pro handling. In particular, the X Pro uses bytes 5-10 for the probe identifier.

Future firmware revisions may change packet contents. Unknown packets are ignored rather than treated as valid readings unless they match one of the known layouts.
