# Protokół Bluetooth (BLE) Green Wallbox – co wiemy

Opis powstał z obserwacji jednego urządzenia (Green Wallbox 2 Pro Max 22 kW, firmware 1.83.0 / 1.90.0, grudzień 2026) i z zapisu ruchu Bluetooth oficjalnej aplikacji na iPhonie. **Nie jest to dokumentacja producenta.** Inne modele lub wersje firmware mogą się różnić.

## Połączenie

- Wallbox rozgłasza się jako `GW_<numer>`.
- **Przyjmuje tylko jedno połączenie Bluetooth naraz.** Gdy połączony jest ESP32, telefon nie połączy się przez Bluetooth (aplikacja przejdzie wtedy na internet), i odwrotnie.
- Nie ma parowania ani szyfrowania BLE. Nie jest potrzebny PIN ani klucz gościa.

## Usługi i charakterystyki

Usługa główna: `B0EB49A6-1400-11ED-861D-0242AC120002`. Charakterystyki mają krótkie, 16-bitowe identyfikatory:

| UUID | Właściwości | Zawartość |
|---|---|---|
| `1401` | read | Konfiguracja (JSON), m.in. `dc.asp` – zapisany prąd, `dc.apap` – Plug&Play, strefa czasowa, wersje firmware |
| `1402` | read, notify | Pomiary i status (JSON), notify mniej więcej co sekundę |
| `1403` | write | **Komendy** (JSON, zapis z odpowiedzią) |
| `1404` | read, notify | **Odpowiedzi na komendy** (JSON) |
| `1405` | read, notify | Lista sieci Wi-Fi (`{"wifiList":[…]}`) |
| `1406`–`1408` | read | Harmonogramy |
| `1409` | read | Karty NFC (`{"nfcCards":[…]}`) |
| `140A` | read, notify | Klucze gości (`{"keys":[…]}`) |

Druga usługa `B0EB49A6-1500-…` (`1501` write, `1502` read/notify) służy prawdopodobnie do aktualizacji firmware. **Nie używaj jej.**

## Format komendy (zapis do 1403)

```json
{"command":20,"userId":1234567,"uuid":"d32cb74a-5b51-452a-8ec6-1bc31a05fe1c","data":{}}
```

- `command` – numer komendy (tabela niżej),
- `userId` – numer konta z aplikacji Green Wallbox (liczba). Jak go znaleźć: README,
- `uuid` – **losowy UUID w wersji 4**, nowy przy każdej komendzie. Wallbox odsyła go w odpowiedzi,
- `data` – parametry komendy (obiekt JSON, często pusty `{}`).

Komenda z identyfikatorem, który nie jest prawdziwym UUID, albo bez poprawnego `userId`, nie zostaje wykonana. Wallbox może wtedy zerwać połączenie.

## Odpowiedź (notify z 1404)

```json
{"uuid":"d32cb74a-5b51-452a-8ec6-1bc31a05fe1c","userId":1234567,"result":0}
```

| `result` | Znaczenie (wg nazw w aplikacji) | Kiedy widzieliśmy |
|---|---|---|
| 0 | OK | start, stop, prąd, odblokuj |
| 3 | BAD_DATA | start bez podłączonego auta; stop, gdy nic się nie ładuje |
| 11 | TIMEOUT | **zablokuj** – mimo to blokada się włącza (sprawdź status) |
| 4, 8, 12, 13, 20, 30, 255 | BAD_PASSWORD, UNAUTHORIZED, NO_DEV, BUSY, PARSE_ERROR, BUILD_ERROR, GENERIC_FAIL | nie wystąpiły |

## Komendy

**Sprawdzone w praktyce:**

| `command` | Działanie | `data` |
|---|---|---|
| 20 | Start ładowania | `{}` |
| 21 | Stop ładowania | `{}` |
| 22 | Odblokuj Wallbox | `{}` |
| 23 | Zablokuj Wallbox | `{}` |
| 30 | Ustaw prąd ładowania | `{"power_set":16}` (A) |

**Nazwy innych komend z aplikacji (niesprawdzone, formatu `data` nie znamy):**
CfgWrite 0, ChangePin 11, CfgRead 15, PlugAndPlayOn 24, PlugAndPlayOff 25, WifiSet 32, ChangeName 40, SetServerConfig 41, ConfigSet 50, LedsSet 51, Authorise 55, SchedulerOn 60, SchedulerOff 61, SchedulerAdd 62, SchedulerEdit 63, SchedulerDel 64, NfcCardAdd 70, NfcCardDel 72, GuestAccessAdd 80, GuestAccessDel 82, refreshWifiList 90, ResetDevice 94.

Nie wysyłaj komend, których działania nie znasz. Szczególnie dotyczy to ResetDevice, ustawień serwera, Wi-Fi i komend aktualizacji.

Aby poznać format kolejnej komendy, podejrzyj aplikację. Instrukcja: [podsluch-iphone.md](podsluch-iphone.md).

## Pomiary (1402)

Przykład (skrócony):

```json
{"timestamp":1797232455,"status":{"short":0,"extended":61800448},
 "meas":{"ene":2169,"wa":0,"wb":0,"wc":0,"ca":0,"cb":0,"cc":0,"va":231.09,"vb":229.16,"vc":237.47,
         "ed":0.00042,"icip":false,"wt":0,"scp":1,"ccs":16,"ds":7,"cr":0,"ct":25567,"cpv":2.79,
         "ts_s":14.5,"ts_e":11.47,"tb":10.15}}
```

| Pole | Znaczenie (ustalone) |
|---|---|
| `ene` | energia całkowita, kWh (zgodna z licznikiem w aplikacji) |
| `ed` | energia bieżącej sesji, kWh |
| `ccs` | ustawiony prąd ładowania, A |
| `va`/`vb`/`vc` | napięcie faz L1–L3, V |
| `ca`/`cb`/`cc` | prąd faz, A |
| `wa`/`wb`/`wc` | moc faz (zakładamy W; do potwierdzenia przy ładowaniu) |
| `ts_s` | temperatura (zgodna z aplikacją), °C |
| `ts_e`, `tb` | inne temperatury (czujnik zewnętrzny?, płytka) |
| `cpv` | napięcie linii CP (pilot). Ok. 2,8 V bez auta |
| `status.extended` | maska bitowa stanu. **Bit `0x10000` = Wallbox zablokowany** (np. 61800448 zablokowany, 61734912 odblokowany) |
| `ds`, `cr`, `ct`, `wt`, `scp`, `icip`, `status.short` | stany wewnętrzne – znaczenie nieustalone |

**Znany problem:** przy odczycie co 10 s niektóre pola (`ccs`, `ds`, `status.extended`) potrafią na moment pokazać inną wartość, np. 13 zamiast 16 A, po czym wracają. Przyczyna jest jeszcze nieustalona. Sterowania to nie dotyczy, ale nie opieraj automatyzacji na pojedynczym odczycie.
