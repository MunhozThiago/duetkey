# DuetKey on Linux

Voice dictation with Hex on Linux (Wayland), no new firmware needed.
Firmware v1.0.1 already sends keys over Wi-Fi, BLE and USB.

## Why a daemon

Hex on Linux binds dictation to a compositor shortcut (Ctrl+Alt+Space by
default) and cannot register a bare modifier like Left Alt, which is what
DuetKey Key1 sends. The daemon bridges that gap:

- Key1 hold: `hex dictation start`; release: `hex dictation stop`
- Key2 tap: Enter, injected through a uinput virtual keyboard
- Both keys: `hex dictation cancel`

Two transports, both installed as systemd user services:

- `duetkey_wifi_daemon.py`: WebSocket to the device (`ws://<ip>/ws`),
  with ping heartbeat and auto-reconnect. The device IP defaults to
  192.168.1.178, override with `DUETKEY_HOST`.
- `duetkey_usb_bridge.py`: reads the USB HID keyboard device directly.

## Install

```bash
tools/linux/install.sh
```

It installs `python3-websocket` and `wl-clipboard` (Hex needs wl-copy to
paste on Wayland), adds you to the `input` group, installs a udev rule so
`/dev/uinput` is group-writable, and enables both services. Log out and
back in once so the group applies.

Also pick a multilingual Hex model for non-English dictation, e.g.
`hex model install parakeet_v3`.

## Troubleshooting

- Dictation starts but nothing pastes: `wl-clipboard` missing.
- Enter does nothing: check `journalctl --user -u duetkey-wifi`; a
  permission error on `/dev/uinput` means the udev rule or group is not
  applied yet.
- Keys stop arriving: the Wi-Fi socket can die silently; the daemon
  pings and reconnects on its own. Device asleep or off Wi-Fi shows as
  reconnect retries in the journal.
- BLE pairing rejected: the device bond belongs to the OS that paired
  first. Use Wi-Fi or USB, or clear bonds from the device web panel.
