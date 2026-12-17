# PC-side tools (no-flash Mode 1 over Wi-Fi)

These Python/PowerShell helpers work with the **stock factory firmware** — they let
you use the Chain DualKey as an AI-companion macro pad over Wi-Fi *without* flashing
custom firmware. (With the custom firmware in this repo, none of this is needed:
everything lives on the device.)

Prereqs: `pip install websocket-client bleak`, device reachable on your LAN
(find its IP in the DualKey web UI or your router; default AP mode: `DualKey_XXXX` /
password `12345678`, page at `http://192.168.4.1`).

| Script | Purpose |
|---|---|
| `dk_ai_daemon.py` | Watches the device WebSocket key stream and synthesises local keystrokes: Key1 hold = LAlt, Key2 tap = Enter, both keys = Esc. Also turns the ring LEDs off after idle. Run: `python dk_ai_daemon.py --host <device-ip>` |
| `dk_mode.py` | Switches the *stock* firmware between AI custom mapping (mode1) and factory preset #10 page-turner (mode2) over the WebSocket, and starts/stops the daemon accordingly |
| `dk_apply_mode1.py` | One-shot: applies the AI custom mapping (Key1 = LAlt, Key2 = Enter) |
| `dk_ws_status.py` | Dumps a live `status_update` snapshot (battery, switch, USB/BLE state, mappings) |
| `dk_ble_scan.py` | Scans for the `DualKey-XXXX` BLE advertisement (HID service 0x1812) |
| `watch-usb.ps1` | Logs USB enumeration changes (handy when debugging charge-only cables / data lines) |

## Known stock-firmware limits these tools work around

- No chord (both-keys) gesture → the daemon synthesises **Esc**
- No slide-switch profiles → `dk_mode.py` switches mappings over Wi-Fi
- No LED auto-off → the daemon blanks the LEDs after idle
- Key-press detection travels over Wi-Fi (~50-200 ms latency), so it is not
  suitable for fast page turning — use BLE/USB (custom firmware) for that
