# DuetKey ⌨️ — AI Keyboard Firmware for Chain DualKey

**[🌐 Live page](https://munhozthiago.github.io/duetkey/)** ·
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![ESP32-S3](https://img.shields.io/badge/target-ESP32--S3-blue.svg)
![ESP-IDF](https://img.shields.io/badge/ESP--IDF-5.5.x-orange.svg)
![USB HID + BLE](https://img.shields.io/badge/HID-USB%20%2B%20BLE-9cf.svg)

> **Two keys. Any AI.** — DuetKey turns the
> **M5Stack Chain DualKey (SKU C147)** — a 2-key ESP32-S3 macro pad with RGB ring
> LEDs, battery, and a 3-position slide switch — into an all-on-device **AI
> keyboard**: hold one key to trigger your AI frontend, tap the other to submit,
> press both to stop. Plus a BLE page-turner mode. No PC software needed.

**Status: ✅ tested on real hardware (2026-12-17; v1.0.1 refinements 2026-12-18)**
— all three switch profiles verified on-device: AI mode (LAlt-hold / Enter /
both-keys→Esc chord), OFF, and BLE+USB page turner.
**Prebuilt binaries:** [v1.0.1 release](https://github.com/MunhozThiago/duetkey/releases/tag/v1.0.1) — no build step needed.

> Based on the official M5Stack factory firmware
> [`m5stack/M5DualKey-UserDemo`](https://github.com/m5stack/M5DualKey-UserDemo)
> @ commit `6f8e3cca24f2537b3dc5252df8064db9fd9a3264` (MIT License — see `LICENSE`).
> All credit for the base firmware, web UI, BLE/USB HID stacks and Chain bus library
> goes to M5Stack. This fork adds three focused features on top.

## What changes vs. factory firmware

The slide switch (which factory firmware only *reports*) now **selects the key
profile**, matching the labels on the device:

| Switch position | Profile | Key1 (left) | Key2 (right) | Both keys | LEDs | Radios |
|---|---|---|---|---|---|---|
| **Left** | 🤖 AI companion (Wi-Fi) | **LAlt held** (hotkey for AI frontends, e.g. Hex dictation) | **Enter** (submit) | **Esc** (stop/cancel) | yellow / green (red = chord) | Wi-Fi + BLE + USB HID |
| **Center** | ⭱ OFF | nothing | nothing | nothing | dark | HID disabled, BLE adv stopped |
| **Right** | 📄 Page turner (BLE) | **PgUp** | **PgDn** | — | blue / cyan | BLE + USB HID (preset #10) |

Plus:

- **Both-keys → Esc chord** in AI mode: holding Key1 (LAlt) and tapping Key2 fires
  Esc and releases everything — a proper "stop generating" gesture that the stock
  firmware cannot do.
- **LED auto-off** after 5 s of key idle (`CONFIG_LIGHT_SLEEP_TIMEOUT_MS`):
  the WS2812 rings blank to save battery; any keypress restores the profile colors.
- Profile changes persist through the existing NVS config (no struct/CRC changes).
- The built-in web config page (AP `DualKey_XXXX`, `http://192.168.4.1`) still works
  and remains useful for LED colors, Chain Bus devices, and Wi-Fi setup.

### Why not just use the stock firmware?

The stock firmware *can* do most of this via its web UI (custom mappings, presets),
but it lacks: the both-keys chord, switch-position profiles (it ignores the switch
for behavior), and an LED idle timer. A PC daemon covering those gaps lives in
[`tools/`](tools/README.md) if you prefer **not** to flash.

## Hardware

- [Product page](https://shop.m5stack.com/products/chain-dual-key-with-esp32-s3) ·
  [Docs & pinout](https://docs.m5stack.com/en/chain/Chain_DualKey) ·
  ESP32-S3FN8, 2× hot-swap MX switches, 2× WS2812B, 350 mAh battery, USB-C, Chain Bus ports

## Linux dictation daemon

Hex on Linux cannot bind a bare Left Alt, so `tools/linux/` ships a Wi-Fi
daemon and a USB bridge: Key1 hold starts dictation, Key2 sends Enter, both
cancel. Install with `tools/linux/install.sh`; details in
`tools/linux/README.md`.

## Build

Requires [ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/index.html)
**v5.5.x** (developed against 5.5.2; upstream targets 5.5.1).

```bash
idf.py set-target esp32s3
idf.py build
# -> build/M5DualKey-UserDemo.bin (plus bootloader/partition artifacts)
```

Component manager dependencies (tinyusb, button, led_indicator, ...) are fetched
automatically per `dependencies.lock`.

## Flash

1. Enter **download mode**: slide switch to **center**, **hold Key1** (the key
   farther from the lanyard hole), plug in USB-C, release Key1.
   The device appears as *"USB JTAG/serial debug unit"* (`VID:PID 303A:1001`).
2. Flash:

```bash
idf.py -p COM<X> flash          # Windows COM port / Linux /dev/ttyACM0 / macOS /dev/cu.usbmodem*
# or plain esptool:
esptool.py --chip esp32s3 -p COM<X> write_flash 0x0 build/ bootloader_args...
```

> ⚠️ **Use a DATA USB-C cable.** Charge-only cables power the device (its web UI
> will report `usb_connected: true, 5.03 V`) while the host sees *nothing* —
> the single most common "bricked-looking" trap with this board.

3. After flashing, the switch position takes effect within ~1 s (the ADC task
   applies the profile once the system is ready).

## Restore factory firmware

- Easiest: [M5Burner](https://burner.m5stack.com/) → Chain DualKey → factory firmware.
- Or dump/restore your own flash image with esptool:

```bash
# backup (do this BEFORE first custom flash!)
esptool.py --chip esp32s3 -p COM<X> read_flash 0x0 0x800000 backup.bin
# restore
esptool.py --chip esp32s3 -p COM<X> write_flash 0x0 backup.bin
```

Do **not** share a full flash dump publicly — it contains your Wi-Fi credentials
and BLE bond keys from NVS.

## Repository layout (changes vs upstream)

| File | Change |
|---|---|
| `main/include/btn_progress.h` | + `btn_progress_set_chord_enabled()` / `btn_progress_is_chord_enabled()` |
| `main/btn_progress.c` | + both-keys→Esc chord state machine (release-all → Esc tap → latch until release) |
| `main/main.cpp` | + `apply_switch_profile()` (left/center/right), `set_profile_leds()`, LED auto-off in `adc_switch_task`, `g_system_ready` gate, rainbow-resume guard for OFF profile |
| `tools/` | PC-side helpers for the *stock* firmware route (daemon, mode switcher, probes) |

Everything else is untouched upstream code.

## License

MIT — see [LICENSE](LICENSE) (upstream M5Stack copyright retained).
This fork: © 2026 MunhozThiago.
