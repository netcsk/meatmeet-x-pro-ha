# MeatMeet X Pro protocol notes

These values are based on captures from a MeatMeet X Pro base (`ME_BOXS01` / `ME-BOXS01`), not assumed from the S Pro implementation.

## BLE

- Base model: `ME-BOXS01`
- Service: `0000f5a0-0000-1000-8000-00805f9b34fb`
- Read/Write/Notify characteristic: `0000f5a1-0000-1000-8000-00805f9b34fb` (handle `0x002e`)
- Normal probe telemetry begins `4D 45 A6 31` (or `4D 45 A6 15`)
- Probe telemetry is pushed automatically over notifications, while base status and session keep-alive commands are written to `0000f5a1`.

The integration connects through Home Assistant's Bluetooth stack, so an ESPHome Bluetooth Proxy can provide the remote radio.

## Client write commands (sent to `0000f5a1`)

| Hex bytes | Purpose | Expected reply |
|---|---|---|
| `4D 45 03 01 01` | Start active app session (prevents 30-minute idle shutoff) | `4D 45 83 01 01` |
| `4D 45 03 00` | Periodic session heartbeat ping | `4D 45 83 01 00` |
| `4D 45 06 00` | Query base station battery percentage | `4D 45 86 01 <percent>` |
| `4D 45 07 00` | Query base station USB power state | `4D 45 87 01 <00\|01>` |

## Normal telemetry

| Bytes | Meaning |
|---|---|
| 0-1 | `ME` |
| 2-3 | `A6 31` (or `A6 15`) |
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

## Short status frames

Solicited replies to client write requests are 5 bytes without a trailing CRC:

`ME <command> 01 <payload>`

Unsolicited status notifications are 6 bytes with a trailing CRC-8 (polynomial `0x07`, initial value `0`, no reflection):

`ME <command> 01 <payload> <CRC8>`

### Observed commands

- **`0x83`:** Session / heartbeat acknowledgment (`01` = session active, `00` = heartbeat ack).
- **`0x86`:** Base station battery percentage (`0x00`–`0x64`, e.g., `0x54` = `84%`).
- **`0x87`:** Base USB power (`0x01` = present, `0x00` = absent). Exposed as **USB Power**.
- **`0x81` / `0x82`:** Observed during app polling; meanings not yet established.

## Reverse-engineering cautions

The S Pro projects use related BLE characteristics and similar temperature layouts, but their frame structure must not be copied into X Pro handling. In particular, the X Pro uses bytes 5-10 for the probe identifier.

Future firmware revisions may change packet contents. Unknown packets are ignored rather than treated as valid readings unless they match one of the known layouts.
