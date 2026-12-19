# Changelog

## 1.1.0 – 2026-12-19

**Fixed: measurements dropping to zero every 10 seconds.**

- Version 1.0 read characteristic `1402` every 10 s (`update_interval: 10s`). In our tests that READ returned a stale, frozen frame: 0 W, 0 A, an old voltage (e.g. 232.08 V on L1) and the session energy from before charging started. Where notifications on `1402` were also enabled, the sensors showed live values every second and briefly fell to zero every 10 s, while the car kept charging normally.
- The `wb_raw_1402` sensor now subscribes to notifications (`notify: true`) and no longer polls (`update_interval: never`). The Wallbox sends a frame about every second, also when idle, so the measurements are live and the "BLE available" check in the Home Assistant script (fresh voltage reading in the last 60 s) keeps working.
- Docs: README ("Lessons learned", tested versions), `docs/protokol-ble.md` (section "Measurements").

**How to update from 1.0:** in your ESPHome YAML, in the `wb_raw_1402` sensor block, replace

```yaml
    update_interval: 10s
```

with

```yaml
    notify: true
    update_interval: never
```

then install it on the ESP32 (OTA). Nothing changes in Home Assistant: entity names stay the same.

Tested on the author's installation (Green Wallbox 2 Pro Max 22 kW, firmware 1.90.0, ESPHome 2026.12.1 / ESP-IDF 6.1.1, Home Assistant 2026.12) during a 3-phase charging session (about 7.4–10 kW): no zero readings after the change. That installation enables the `1402` notifications in a separate sensor block; this repository does it in the same block, which is the standard ESPHome way. Please report in an Issue if it behaves differently for you.

## 1.0.0 – 2026-12-15

First public version: measurements from `1402`, start/stop (20/21), unlock/lock (22/23), set current (30), replies on `1404`, Home Assistant script (Bluetooth first, cloud as fallback), protocol notes and iPhone capture guide.
