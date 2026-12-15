# Jak podejrzeć komendy aplikacji Green Wallbox (iPhone)

Dzięki temu poznaliśmy format komend. Tak samo możesz nauczyć się kolejnych, np. Plug&Play albo harmonogramów.

1. **Profil Bluetooth Apple.** Na iPhonie, w Safari: <https://developer.apple.com/bug-reporting/profiles-and-logs/?platform=ios> → „Bluetooth” → Profile. Zaloguj się Apple ID, zainstaluj profil w Ustawieniach („Pobrano profil”). Profil wygasa sam po kilku dniach.
2. **Zwolnij Wallbox.** Jeśli ESP32 jest połączony, wyłącz w Home Assistant przełącznik „Polaczenie BLE”. Wallbox przyjmuje tylko jedno połączenie.
3. **Wymuś Bluetooth w aplikacji.** Przy Wallboxie włącz tryb samolotowy, a potem z powrotem tylko Bluetooth (Wi-Fi wyłączone). Inaczej aplikacja może wysłać komendę przez internet i w logu nic nie będzie.
4. **Wykonaj czynności w aplikacji.** Rób przerwy po kilka sekund i zapamiętaj kolejność oraz godzinę.
5. **Zapisz log (sysdiagnose).** Krótko naciśnij jednocześnie oba przyciski głośności i boczny (ok. ¼ s). Albo: Ustawienia → Dostępność → Dotyk → AssistiveTouch → dodaj akcję „Analiza” i ją stuknij. Odczekaj ok. 10 minut.
6. **Przenieś plik.** Ustawienia → Prywatność i ochrona → Analityka i ulepszenia → Dane analityczne → `sysdiagnose_…` → AirDrop na komputer.
7. **Wyciągnij log Bluetooth i odczytaj komendy:**

```bash
tar -xzf sysdiagnose_*.tar.gz --wildcards '*/logs/Bluetooth/bluetoothd-hci-latest.pklg'
python3 tools/pklg_att.py sysdiagnose_*/logs/Bluetooth/bluetoothd-hci-latest.pklg | grep -E 'WRITE_REQ|h=0x0031'
```

Paczka sysdiagnose zawiera dużo danych diagnostycznych telefonu. **Nie publikuj jej i nie wysyłaj nikomu.** Po wyciągnięciu pliku `.pklg` ją usuń. W samym logu też jest Twój `userId`, więc zamaskuj go, zanim gdziekolwiek wkleisz fragment.
