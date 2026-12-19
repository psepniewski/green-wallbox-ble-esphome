# Green Wallbox Bluetooth (BLE) protocol – what we know

These notes come from observing a single device (Green Wallbox 2 Pro Max 22 kW, firmware 1.83.0 / 1.90.0, December 2026) and from Bluetooth captures of the official iPhone app. **This is not manufacturer documentation.** Other models or firmware versions may differ.

## Connection

- The Wallbox advertises as `GW_<number>`.
- **It accepts only one Bluetooth connection at a time.** While the ESP32 is connected, a phone cannot connect over Bluetooth (the app then falls back to the internet), and vice versa.
- There is no BLE pairing or encryption. No PIN or guest key is needed.

## Services and characteristics

Main service: `B0EB49A6-1400-11ED-861D-0242AC120002`. Characteristics use short 16-bit identifiers:

| UUID | Properties | Content |
|---|---|---|
| `1401` | read | Configuration (JSON), e.g. `dc.asp` – stored current, `dc.apap` – Plug&Play, time zone, firmware versions |
| `1402` | read, notify | Measurements and status (JSON), notified roughly every second |
| `1403` | write | **Commands** (JSON, write with response) |
| `1404` | read, notify | **Command replies** (JSON) |
| `1405` | read, notify | Wi-Fi network list (`{"wifiList":[…]}`) |
| `1406`–`1408` | read | Schedules |
| `1409` | read | NFC cards (`{"nfcCards":[…]}`) |
| `140A` | read, notify | Guest keys (`{"keys":[…]}`) |

A second service, `B0EB49A6-1500-…` (`1501` write, `1502` read/notify), is probably used for firmware updates. **Do not use it.**

## Command format (write to 1403)

```json
{"command":20,"userId":1234567,"uuid":"d32cb74a-5b51-452a-8ec6-1bc31a05fe1c","data":{}}
```

- `command` – command number (see table below),
- `userId` – your account number from the Green Wallbox app (a number). How to find it: see the README,
- `uuid` – a **random version 4 UUID**, new for every command. The Wallbox echoes it in the reply,
- `data` – command parameters (JSON object, often empty `{}`).

A command whose identifier is not a real UUID, or without a valid `userId`, is not executed. The Wallbox may drop the connection in that case.

## Reply (notify on 1404)

```json
{"uuid":"d32cb74a-5b51-452a-8ec6-1bc31a05fe1c","userId":1234567,"result":0}
```

| `result` | Meaning (names from the app) | When we saw it |
|---|---|---|
| 0 | OK | start, stop, set current, unlock |
| 3 | BAD_DATA | start with no car plugged in; stop when nothing is charging |
| 11 | TIMEOUT | **lock** – the lock still engages (check the status) |
| 4, 8, 12, 13, 20, 30, 255 | BAD_PASSWORD, UNAUTHORIZED, NO_DEV, BUSY, PARSE_ERROR, BUILD_ERROR, GENERIC_FAIL | not observed |

## Commands

**Verified in practice:**

| `command` | Action | `data` |
|---|---|---|
| 20 | Start charging | `{}` |
| 21 | Stop charging | `{}` |
| 22 | Unlock the Wallbox | `{}` |
| 23 | Lock the Wallbox | `{}` |
| 30 | Set charging current | `{"power_set":16}` (A) |

**Other command names found in the app (not tested, `data` format unknown):**
CfgWrite 0, ChangePin 11, CfgRead 15, PlugAndPlayOn 24, PlugAndPlayOff 25, WifiSet 32, ChangeName 40, SetServerConfig 41, ConfigSet 50, LedsSet 51, Authorise 55, SchedulerOn 60, SchedulerOff 61, SchedulerAdd 62, SchedulerEdit 63, SchedulerDel 64, NfcCardAdd 70, NfcCardDel 72, GuestAccessAdd 80, GuestAccessDel 82, refreshWifiList 90, ResetDevice 94.

Do not send commands you do not understand – especially ResetDevice, server settings, Wi-Fi and update commands.

To learn the format of another command, capture the app's traffic. Instructions: [podsluch-iphone.md](podsluch-iphone.md).

## Measurements (1402)

**Use notifications, not reads.** The Wallbox pushes a fresh frame on `1402` roughly every second (also when idle). A periodic READ of `1402` returned a stale, frozen frame in our tests (December 2026): `wa`/`wb`/`wc` = 0, `ca`/`cb`/`cc` = 0, an old voltage and the `ed` value from before the session started. Subscribe to notifications only (ESPHome: `notify: true`, `update_interval: never`).

Example (shortened):

```json
{"timestamp":1797232455,"status":{"short":0,"extended":61800448},
 "meas":{"ene":2169,"wa":0,"wb":0,"wc":0,"ca":0,"cb":0,"cc":0,"va":231.09,"vb":229.16,"vc":237.47,
         "ed":0.00042,"icip":false,"wt":0,"scp":1,"ccs":16,"ds":7,"cr":0,"ct":25567,"cpv":2.79,
         "ts_s":14.5,"ts_e":11.47,"tb":10.15}}
```

| Field | Meaning (confirmed) |
|---|---|
| `ene` | total energy, kWh (matches the counter in the app) |
| `ed` | current session energy, kWh |
| `ccs` | configured charging current, A |
| `va`/`vb`/`vc` | phase voltage L1–L3, V |
| `ca`/`cb`/`cc` | phase current, A |
| `wa`/`wb`/`wc` | phase power, W (confirmed while charging: about 2.5 kW per phase at 11 A) |
| `ts_s` | temperature (matches the app), °C |
| `ts_e`, `tb` | other temperatures (external sensor?, board) |
| `cpv` | CP (control pilot) line voltage, about 2.8 V with no car |
| `status.extended` | status bit mask. **Bit `0x10000` = Wallbox locked** (e.g. 61800448 locked, 61734912 unlocked) |
| `ds`, `cr`, `ct`, `wt`, `scp`, `icip`, `status.short` | internal states – meaning unknown |

**Resolved in 1.1:** version 1.0 polled `1402` every 10 s, and some fields (`ccs`, `ds`, `status.extended`) briefly showed a different value, e.g. 13 instead of 16 A, before returning. These were most likely the stale frames returned by the READ (see the top of this section): the 13 A matched a limit set earlier in the app. With notifications only, we have not seen it since.
