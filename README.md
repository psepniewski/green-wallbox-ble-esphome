# Green Wallbox – local Bluetooth control (ESP32 + ESPHome + Home Assistant)

Read measurements from and control a **Green Wallbox** EV charger without the vendor cloud. A cheap ESP32 board running ESPHome talks to the Wallbox over Bluetooth Low Energy (BLE) and exposes everything to Home Assistant.

**What works:**
- live measurements (about every second, pushed by the Wallbox): phase voltages, currents and power, total and session energy, current limit, temperature, lock state;
- **start and stop charging**, **set the charging current** (6–32 A), **lock and unlock** the Wallbox;
- every command is acknowledged by the Wallbox (sensor "Odpowiedz" = *reply*);
- a Home Assistant script that tries Bluetooth first and falls back to the cloud if BLE is unavailable.

> ⚠️ **Unofficial community project.** Not affiliated with or endorsed by the manufacturer of Green Wallbox. The protocol was worked out by observing one device, and the manufacturer may change it with any firmware update. Use at your own risk. An EV charger is a high-power device: do not open its enclosure and do not send commands you do not understand.

Tested on: Green Wallbox 2 Pro Max 22 kW, firmware 1.83.0 / 1.90.0 (Dec 2026), ESPHome 2026.11–2026.12 (ESP-IDF 6.1), Home Assistant 2026.12.

**Current version: 1.1.0** (2026-12-19) – see [CHANGELOG.md](CHANGELOG.md). If you installed 1.0, update your ESPHome YAML (one sensor block, see the changelog).

## How it works

```
Home Assistant ⇄ (Wi-Fi, ESPHome API) ⇄ ESP32 ⇄ (Bluetooth LE) ⇄ Green Wallbox
```

The Wallbox accepts JSON commands written to characteristic `1403` and replies with notifications on `1404`:

```json
{"command": 30, "userId": 1234567, "uuid": "<random UUID v4>", "data": {"power_set": 16}}
```

| Command | Meaning | `data` |
|---|---|---|
| 20 | start charging | `{}` |
| 21 | stop charging | `{}` |
| 22 | unlock | `{}` |
| 23 | lock | `{}` |
| 30 | set current | `{"power_set": 6–32}` |

Reply codes: `0` OK, `3` rejected (e.g. start with no car plugged in), `11` timeout. Full protocol notes: [docs/protokol-ble.md](docs/protokol-ble.md).

## What you need

- an **ESP32** board (e.g. ESP32-WROOM DevKit, about €8) with a USB power supply, within Bluetooth range of the Wallbox (a few metres);
- Home Assistant with the **ESPHome Device Builder** add-on;
- **good Wi-Fi coverage** where the ESP32 is mounted (see "Wi-Fi" below);
- the Wallbox Bluetooth MAC address and your **userId** (see below).

## Step-by-step setup

1. **Find the Wallbox MAC address.** In **nRF Connect** (iOS/Android) scan for a device named `GW_…` and note its address. Alternatively, add the ESP32 as a Bluetooth proxy and read the address in Home Assistant (Settings → Bluetooth).
2. **Find your userId** (your account number in the Green Wallbox app). Options:
   - in nRF Connect, connect to the Wallbox and read characteristic `1409` (NFC cards). In our case the card's `uid` field equalled the userId. **Disconnect afterwards** – the Wallbox accepts only one connection at a time;
   - or capture any command sent by the app: [docs/podsluch-iphone.md](docs/podsluch-iphone.md).
3. **Add secrets** in ESPHome → Secrets:
   ```yaml
   wifi_ssid: "YourNetwork"
   wifi_password: "YourPassword"
   wallbox_user_id: "1234567"
   ```
4. **Create the device** in ESPHome from [esphome/green-wallbox-ble.yaml](esphome/green-wallbox-ble.yaml) and set `wallbox_mac`. Flash it over USB the first time, then over Wi-Fi (OTA).
5. **Add the device to Home Assistant.** It is discovered automatically via ESPHome.
6. **Check it:** the sensors "Napiecie L1/L2/L3" (*voltage*) and "Energia calkowita" (*total energy*) should match the app. In Developer tools → Actions run `esphome.green_wallbox_ble_ustaw_prad` with `prad: 10`. The "Odpowiedz" sensor should show `"result":0` and "Limit pradu" (*current limit*) should change to 10 A.
7. *(Optional)* add the script [homeassistant/script_wallbox_komenda.yaml](homeassistant/script_wallbox_komenda.yaml) and use it in automations instead of calling the actions directly.

Entity and action names are in Polish; feel free to rename them in the YAML.

## Home Assistant actions

| Action | Effect |
|---|---|
| `esphome.green_wallbox_ble_start` | start charging |
| `esphome.green_wallbox_ble_stop` | stop charging |
| `esphome.green_wallbox_ble_ustaw_prad` (`prad`) | set charging current, 6–32 A |
| `esphome.green_wallbox_ble_zablokuj` | lock the Wallbox |
| `esphome.green_wallbox_ble_odblokuj` | unlock the Wallbox |
| `esphome.green_wallbox_ble_wyslij_surowe` (`tekst`) | send raw JSON (for testing) |

Example automation – charge on the cheaper night tariff:

```yaml
triggers:
  - trigger: time
    at: "22:01:00"
actions:
  - action: script.wallbox_komenda
    data: {komenda: odblokuj}      # unlock
  - action: script.wallbox_komenda
    data: {komenda: prad, prad: 16} # 16 A
  - action: script.wallbox_komenda
    data: {komenda: start}
```

## Lessons learned

- **One Bluetooth connection at a time.** While the ESP32 is connected, the phone app works over the internet. Before a Wallbox firmware update (possible only over Bluetooth), turn off the "Polaczenie BLE" (*BLE connection*) switch.
- **Lock (command 23)** always replies with code 11 ("timeout"), but it does lock. Use the "Zablokowany" (*locked*) sensor to confirm.
- **Start without a car plugged in** is rejected with code 3. This is expected.
- **Wi-Fi.** If the board "freezes" or keeps dropping out of Home Assistant, check whether it connects through a **Wi-Fi range extender** with the same network name. Through such an extender (TP-Link TL-WA850RE) our ESPHome API connection kept resetting ("Connection reset by peer"). Pinning the ESP32 to the main access point (`bssid:` in the `wifi` section) fixed it. You can read the BSSID from the "WiFi BSSID" sensor or from the extender's admin page ("host network"). `reboot_timeout` restarts the board if it loses connectivity.
- **Do not poll `1402`, use notifications.** Reading characteristic `1402` periodically (`update_interval: 10s` in version 1.0) returned a **stale, frozen frame**: 0 W, 0 A, an old voltage and the session energy from before charging started. With notifications enabled at the same time, the sensors dropped to zero for a moment every 10 s while the car kept charging normally. Version 1.1 subscribes to notifications only (`notify: true`, `update_interval: never`). The Wallbox sends them about every second, also when it is idle.
- **Logging.** Do not log full `1402` frames every second at INFO/DEBUG level – it puts a heavy load on the ESP32.

## Repository layout

```
esphome/green-wallbox-ble.yaml             ESP32 configuration
CHANGELOG.md                               version history
homeassistant/script_wallbox_komenda.yaml  HA script: Bluetooth first, cloud as fallback
docs/protokol-ble.md                       protocol notes: characteristics, commands, fields
docs/podsluch-iphone.md                    how to capture more app commands from an iPhone
tools/pklg_att.py                          parser for iPhone Bluetooth logs (.pklg)
```

## Contributing

Please open an Issue with: other models or firmware versions (works / doesn't work), the meaning of the `ds`, `cr`, `ct` and `status.extended` fields, or the format of further commands (Plug&Play, schedules, LED). **Mask your userId, MAC addresses and NFC card numbers before posting logs.**

## License

MIT – see [LICENSE](LICENSE). Trademarks belong to their respective owners.

---

### Streszczenie po polsku

Nieoficjalna konfiguracja ESPHome do **lokalnego sterowania ładowarką Green Wallbox przez Bluetooth (BLE)** z Home Assistanta, przy użyciu płytki ESP32. Pozwala odczytywać pomiary na bieżąco, mniej więcej co sekundę (napięcia, prądy, moc, energię, temperaturę, stan blokady), uruchamiać i zatrzymywać ładowanie, ustawiać prąd (6–32 A) oraz blokować i odblokowywać Wallbox bez chmury producenta. Komendy to JSON zapisywany do charakterystyki `1403` (`{"command":N,"userId":…,"uuid":"<uuid4>","data":{…}}`), a odpowiedzi przychodzą jako powiadomienia na `1404`. Znane komendy: 20 start, 21 stop, 22 odblokowanie, 23 blokada, 30 ustawienie prądu (`{"power_set":A}`). Instalacja: wgraj `esphome/green-wallbox-ble.yaml` na ESP32, ustaw adres MAC Wallboxa i swój userId w sekretach, a urządzenie pojawi się w Home Assistant. Szczegóły protokołu i instrukcja podsłuchu aplikacji są w katalogu `docs/` (po angielsku). Aktualna wersja: 1.1.0 (19.12.2026) – pomiary tylko z powiadomień `1402`, bez cyklicznego odczytu, który zwracał zamrożoną ramkę z zerami (szczegóły w CHANGELOG.md). Używasz na własną odpowiedzialność; projekt nie jest związany z producentem.
