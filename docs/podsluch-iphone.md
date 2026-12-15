# How to capture Green Wallbox app commands (iPhone)

This is how we learned the command format. You can use the same method to learn further commands, e.g. Plug&Play or schedules.

1. **Apple Bluetooth profile.** On the iPhone, in Safari: <https://developer.apple.com/bug-reporting/profiles-and-logs/?platform=ios> → "Bluetooth" → Profile. Sign in with your Apple ID and install the profile in Settings ("Profile Downloaded"). The profile expires by itself after a few days.
2. **Free up the Wallbox.** If the ESP32 is connected, turn off the "Polaczenie BLE" (*BLE connection*) switch in Home Assistant. The Wallbox accepts only one connection.
3. **Force Bluetooth in the app.** Next to the Wallbox, turn on Airplane Mode, then turn only Bluetooth back on (Wi-Fi off). Otherwise the app may send the command over the internet and nothing will show up in the log.
4. **Perform the actions in the app.** Pause a few seconds between them and note the order and the time.
5. **Save the log (sysdiagnose).** Briefly press both volume buttons and the side button at the same time (about ¼ s). Or: Settings → Accessibility → Touch → AssistiveTouch → add the "Analytics" action and tap it. Wait about 10 minutes.
6. **Transfer the file.** Settings → Privacy & Security → Analytics & Improvements → Analytics Data → `sysdiagnose_…` → AirDrop to your computer.
7. **Extract the Bluetooth log and read the commands:**

```bash
tar -xzf sysdiagnose_*.tar.gz --wildcards '*/logs/Bluetooth/bluetoothd-hci-latest.pklg'
python3 tools/pklg_att.py sysdiagnose_*/logs/Bluetooth/bluetoothd-hci-latest.pklg | grep -E 'WRITE_REQ|h=0x0031'
```

A sysdiagnose archive contains a lot of diagnostic data from your phone. **Do not publish it or send it to anyone.** Delete it after extracting the `.pklg` file. The log itself also contains your `userId`, so mask it before pasting any excerpt anywhere.
