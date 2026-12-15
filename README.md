# Green Wallbox – lokalne sterowanie przez Bluetooth (ESP32 + ESPHome + Home Assistant)

Odczyt pomiarów i sterowanie ładowarką **Green Wallbox** bez chmury producenta. Używamy taniej płytki ESP32 z ESPHome, która łączy się z Wallboxem przez Bluetooth (BLE).

**Co działa:**
- pomiary co 10 s: napięcia, prądy, moc faz, energia całkowita i sesji, ustawiony prąd, temperatura, stan blokady;
- **start i stop ładowania**, **ustawienie prądu** (6–32 A), **blokada i odblokowanie** Wallboxa;
- potwierdzenie każdej komendy przez Wallbox (czujnik „Odpowiedz”);
- skrypt Home Assistant: najpierw Bluetooth, a gdy ten nie działa – chmura.

> ⚠️ **Nieoficjalny projekt społecznościowy.** Nie jest związany z producentem Green Wallbox. Protokół ustaliliśmy obserwacją jednego urządzenia, a producent może go zmienić w każdej aktualizacji. Używasz na własną odpowiedzialność. Ładowarka to urządzenie dużej mocy: nie otwieraj jej obudowy i nie wysyłaj komend, których działania nie znasz.

Sprawdzone na: Green Wallbox 2 Pro Max 22 kW, firmware 1.83.0 / 1.90.0 (XII 2026), ESPHome 2026.11, Home Assistant 2026.12.

## Jak to działa

```
Home Assistant ⇄ (Wi-Fi, API ESPHome) ⇄ ESP32 ⇄ (Bluetooth LE) ⇄ Green Wallbox
```

Wallbox przyjmuje komendy w JSON-ie na charakterystyce `1403` i odpowiada na `1404`. Szczegóły protokołu: [docs/protokol-ble.md](docs/protokol-ble.md).

## Czego potrzebujesz

- płytka **ESP32** (np. ESP32-WROOM DevKit, ok. 30–40 zł) z zasilaczem USB, w zasięgu Bluetooth Wallboxa (kilka metrów);
- Home Assistant z dodatkiem (aplikacją) **ESPHome Device Builder**;
- **dobry zasięg Wi-Fi** w miejscu montażu ESP32 (patrz „Wi-Fi” niżej);
- adres MAC Bluetooth Wallboxa i Twój **userId** (patrz niżej).

## Instalacja krok po kroku

1. **Znajdź adres MAC Wallboxa.** W aplikacji **nRF Connect** (iOS/Android) wyszukaj urządzenie `GW_…` i zanotuj jego adres. Możesz też dodać ESP32 jako Bluetooth proxy i odczytać adres w Home Assistant (Ustawienia → Bluetooth).
2. **Znajdź swój userId** (numer konta w aplikacji Green Wallbox). Sposoby:
   - w nRF Connect połącz się z Wallboxem i odczytaj charakterystykę `1409` (karty NFC). U nas pole `uid` karty było równe userId. **Rozłącz się potem**, bo Wallbox przyjmuje tylko jedno połączenie;
   - albo podejrzyj dowolną komendę aplikacji: [docs/podsluch-iphone.md](docs/podsluch-iphone.md).
3. **Dodaj sekrety** w ESPHome → Secrets:
   ```yaml
   wifi_ssid: "TwojaSiec"
   wifi_password: "TwojeHaslo"
   wallbox_user_id: "1234567"
   ```
4. **Utwórz urządzenie** w ESPHome z pliku [esphome/green-wallbox-ble.yaml](esphome/green-wallbox-ble.yaml). Ustaw w nim `wallbox_mac`. Pierwsze wgranie zrób przez USB, kolejne przez Wi-Fi (OTA).
5. **Dodaj urządzenie w Home Assistant.** Zostanie wykryte automatycznie (ESPHome).
6. **Sprawdź:** czujniki „Napiecie L1/L2/L3” i „Energia calkowita” powinny mieć wartości zgodne z aplikacją. W Narzędziach → Akcje wywołaj `esphome.green_wallbox_ble_ustaw_prad` z `prad: 10`. Czujnik „Odpowiedz” powinien pokazać `"result":0`, a „Limit pradu” zmienić się na 10 A.
7. *(Opcjonalnie)* dodaj skrypt [homeassistant/script_wallbox_komenda.yaml](homeassistant/script_wallbox_komenda.yaml) i używaj go w automatyzacjach zamiast bezpośrednich akcji.

## Akcje w Home Assistant

| Akcja | Działanie |
|---|---|
| `esphome.green_wallbox_ble_start` | start ładowania |
| `esphome.green_wallbox_ble_stop` | stop ładowania |
| `esphome.green_wallbox_ble_ustaw_prad` (`prad`) | prąd ładowania 6–32 A |
| `esphome.green_wallbox_ble_zablokuj` | blokada Wallboxa |
| `esphome.green_wallbox_ble_odblokuj` | odblokowanie |
| `esphome.green_wallbox_ble_wyslij_surowe` (`tekst`) | surowy JSON do testów |

Przykład automatyzacji – ładowanie w tańszej taryfie:

```yaml
triggers:
  - trigger: time
    at: "22:01:00"
actions:
  - action: script.wallbox_komenda
    data: {komenda: odblokuj}
  - action: script.wallbox_komenda
    data: {komenda: prad, prad: 16}
  - action: script.wallbox_komenda
    data: {komenda: start}
```

## Ważne uwagi z praktyki

- **Jedno połączenie Bluetooth naraz.** Gdy ESP32 jest połączony, aplikacja na telefonie działa przez internet. Do aktualizacji firmware Wallboxa (możliwa tylko przez Bluetooth) wyłącz najpierw przełącznik „Polaczenie BLE”.
- **Blokada (komenda 23)** zawsze odpowiada kodem 11 („timeout”), ale działa. Potwierdzenie daje czujnik „Zablokowany”.
- **Start bez podłączonego auta** jest odrzucany (kod 3). To normalne.
- **Wi-Fi.** Jeśli płytka „zawiesza się” albo co chwilę znika z Home Assistant, sprawdź, czy nie łączy się przez **wzmacniacz Wi-Fi** z tą samą nazwą sieci. U nas przez taki wzmacniacz (TP-Link TL-WA850RE) API ESPHome było zrywane („Connection reset by peer”). Pomogło przypięcie ESP32 do głównego punktu dostępowego (`bssid:` w sekcji `wifi`). BSSID odczytasz z czujnika „WiFi BSSID” albo z panelu wzmacniacza („sieć główna”). `reboot_timeout` restartuje płytkę, gdy straci łączność.
- **Logowanie.** Nie loguj całych ramek z `1402` co sekundę na poziomie INFO/DEBUG, bo to mocno obciąża ESP32.

## Struktura repozytorium

```
esphome/green-wallbox-ble.yaml          konfiguracja ESP32
homeassistant/script_wallbox_komenda.yaml  skrypt HA: Bluetooth, awaryjnie chmura
docs/protokol-ble.md                    opis protokołu (charakterystyki, komendy, pola)
docs/podsluch-iphone.md                 jak podejrzeć kolejne komendy aplikacji
tools/pklg_att.py                       parser logu Bluetooth z iPhone'a
```

## Chcesz pomóc?

Zgłoś w Issues: inny model lub wersję firmware (działa / nie działa), znaczenie pól `ds`, `cr`, `ct`, `status.extended` albo format kolejnych komend (Plug&Play, harmonogramy, LED). **Przed wklejeniem logów zamaskuj swój userId, adresy MAC i numery kart NFC.**

## Licencja

MIT – patrz [LICENSE](LICENSE). Nazwy handlowe należą do ich właścicieli.

---

### English summary

Unofficial ESPHome configuration for **local Bluetooth (BLE) control of Green Wallbox EV chargers** via an ESP32, with Home Assistant. You can read measurements, start/stop charging, set the current (6–32 A) and lock/unlock the charger without the vendor cloud. Commands are JSON written to characteristic `1403` (`{"command":N,"userId":…,"uuid":"<uuid4>","data":{…}}`), and replies arrive as notifications on `1404`. Known commands: 20 start, 21 stop, 22 unlock, 23 lock, 30 set current (`{"power_set":A}`). See `docs/protokol-ble.md` (Polish). Use at your own risk; not affiliated with the manufacturer.
