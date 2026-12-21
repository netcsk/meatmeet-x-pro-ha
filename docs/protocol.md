# MeatMeet X Pro protocol notes

These values are based on packet captures from a MeatMeet X Pro base (`ME_BOXS01` / `ME-BOXS01`), not assumed from the S Pro implementation.

## BLE

* Base model: `ME-BOXS01`
* Service: `0000f5a0-0000-1000-8000-00805f9b34fb`
* Read/Write/Notify characteristic: `0000f5a1-0000-1000-8000-00805f9b34fb` (observed on handle `0x002e`)
* Probe telemetry is pushed automatically over notifications (`4D 45 A6 31 ...` or `4D 45 A6 15 ...`), while base status, display unit, and target temperature commands are written to `0000f5a1`.

The integration connects through Home Assistant's Bluetooth stack, so an ESPHome Bluetooth Proxy can provide the remote radio.

## Client write commands (sent to `0000f5a1`)

| Hex bytes | Purpose | Observed reply |
|---|---|---|
| `4D 45 03 00` | Session heartbeat & query display unit | `4D 45 83 01 <00=°F \| 01=°C>` |
| `4D 45 03 01 00` | Set base display unit to Fahrenheit (`°F`) | `4D 45 83 01 00` |
| `4D 45 03 01 01` | Set base display unit to Celsius (`°C`) | `4D 45 83 01 01` |
| `4D 45 06 00` | Query base station battery percentage | `4D 45 86 01 <percent>` |
| `4D 45 07 00` | Query base station USB power state | `4D 45 87 01 <00 \| 01>` |
| `4D 45 29 08 <6-byte MAC> <uint16 LE temp_c * 100>` | Set probe target temperature | `4D 45 A9 08 <6-byte MAC> <uint16 LE temp_c * 100>` |

## Normal probe telemetry (`0xA6`)

| Bytes | Meaning |
|---|---|
| 0–1 | `ME` (`0x4D 0x45`) |
| 2–3 | `A6 31` (or `A6 15`) |
| 4 | Probe number |
| 5–10 | Six-byte probe MAC identifier |
| 11–12 | Internal sensor 1 (Tip), `uint16 LE / 100 °C` |
| 13 | Ambient temperature, `uint8 °C` |
| 14 | Unknown/reserved |
| 15 | Probe battery, `uint8 %` |
| 16–17 | Internal sensor 2, `uint16 LE / 100 °C` |
| 18–19 | Internal sensor 3, `uint16 LE / 100 °C` |
| 20–21 | Internal sensor 4, `uint16 LE / 100 °C` |
| 22–23 | Internal sensor 5 (Handle), `uint16 LE / 100 °C` |
| 24–26 | Unknown/reserved |
| 27 | Docked state (`0x01` = probe seated in base slot, `0x00` = removed/active) |
| 28–52 | Unmapped counters/metadata |
| 53 | Trailing frame byte / checksum |

Sensor ordering confirmed by controlled testing:

1. Tip
2. Internal 2
3. Internal 3
4. Internal 4
5. Handle-side sensor

## Target temperature frames (`0x29` / `0xA9`)

* **Client write (`0x29`, 12 bytes):** `4D 45 29 08 <6-byte probe MAC> <uint16 LE temp_c * 100>`
* **Base acknowledgment (`0xA9`, 12 bytes):** `4D 45 A9 08 <6-byte probe MAC> <uint16 LE temp_c * 100>`
* **Unsolicited base push when adjusted on dock (`0xA9`, 13 bytes):** `4D 45 A9 08 <6-byte probe MAC> <uint16 LE temp_c * 100> <CRC8>`

Note that the physical base firmware stores target temperatures internally in whole degrees Celsius, so targets dialed in Fahrenheit on the dock are transmitted as the nearest whole-Celsius value (`temp_c * 100`).

## Short status frames

Solicited replies to client write requests are 5 bytes without a trailing CRC:

`ME <command> 01 <payload>`

Unsolicited status notifications are 6 bytes with a trailing CRC-8 (polynomial `0x07`, initial value `0`, no reflection):

`ME <command> 01 <payload> <CRC8>`

### Observed status commands

* **`0x83`:** Base display unit (`0x00` = Fahrenheit `°F`, `0x01` = Celsius `°C`).
* **`0x86`:** Base station battery percentage (`0x00`–`0x64`, e.g., `0x54` = `84%`).
* **`0x87`:** Base USB power (`0x01` = present, `0x00` = absent).
* **`0x81` / `0x82`:** Observed during official app polling; meanings not yet established.

## Reverse-engineering cautions

The S Pro projects use related BLE characteristics and similar temperature layouts, but their frame structure must not be copied into X Pro handling. In particular, the X Pro uses bytes 5–10 for the probe identifier and byte 27 for the docked state.

Future firmware revisions may change packet contents. Unknown packets are ignored rather than treated as valid readings unless they match one of the known layouts.
