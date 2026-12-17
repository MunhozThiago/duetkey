"""
Chain DualKey - Mode 1 (AI companion) Wi-Fi daemon.  v3

Device key gestures (factory firmware, custom mapping Key1=LAlt hold, Key2=Enter):
  Key1 (left)  hold      -> Left Alt held (Hex dictation hotkey)
  Key2 (right) solo      -> Enter tap (submit)
  Both keys together     -> Esc tap (stop / cancel)

LED auto-off (battery saver):
  After --led-off-after seconds with no key activity, sets both key LEDs
  to black over the WebSocket. On the next key press it restores the
  configured colors. (Factory firmware note: both-black + a keypress makes
  the firmware briefly resume its rainbow animation before we restore.)

Usage:  python dk_ai_daemon.py [--host 192.168.1.178] [--led-off-after 60]
                               [--led-left 0xFF0000] [--led-right 0x00FF00]
                               [--dry-run]
"""
import argparse, ctypes, ctypes.wintypes as wt, json, time
import websocket

VK_LALT, VK_RETURN, VK_ESCAPE = 0xA4, 0x0D, 0x1B
KDOWN, KUP = 0x0000, 0x0002

user32 = ctypes.windll.user32

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]
class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]
class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]
class INPUTREQ(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _INPUTUNION)]

user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUTREQ), ctypes.c_int]
user32.SendInput.restype = wt.UINT

DRY_RUN = False
LOGFILE = r"C:\Users\HOMELAB\Code\dual-key\ai-daemon.log"

def send_key_event(vk, flags):
    if DRY_RUN:
        return
    inp = INPUTREQ()
    inp.type = 1  # INPUT_KEYBOARD
    inp.u.ki = KEYBDINPUT(vk, 0, flags, 0, 0)
    n = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUTREQ))
    if n != 1:
        log(f"SendInput ERR vk=0x{vk:02X} n={n} err={ctypes.get_last_error()}")

def tap_key(vk):
    send_key_event(vk, KDOWN)
    time.sleep(0.05)
    send_key_event(vk, KUP)

def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    try:
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass

def parse_color(s):
    s = s.strip().replace("0x", "").replace("0X", "")
    return int(s, 16)

def main():
    global DRY_RUN
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="192.168.1.178")
    ap.add_argument("--led-off-after", type=float, default=60.0,
                    help="seconds of key idle before LEDs turn off (0=disabled)")
    ap.add_argument("--led-left", default="0xFF0000", help="Key1 LED color to restore (hex RGB)")
    ap.add_argument("--led-right", default="0x00FF00", help="Key2 LED color to restore (hex RGB)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    DRY_RUN = args.dry_run

    led_left = parse_color(args.led_left)
    led_right = parse_color(args.led_right)
    led_off_after = args.led_off_after

    log(f"AI daemon v3 started host={args.host} led_off_after={led_off_after}s "
        f"restore=({led_left:#08x},{led_right:#08x}) dry_run={DRY_RUN}")

    while True:
        ws = None
        try:
            ws = websocket.create_connection(f"ws://{args.host}/ws", timeout=10)
            ws.settimeout(0.05)
            ws.send(json.dumps({"type": "get_status"}))
            log("connected to DualKey WebSocket")
        except Exception as e:
            log(f"connect failed ({e}); retry in 3s")
            time.sleep(3)
            continue

        prev_l = prev_r = False
        alt_held = False
        leds_off = False
        last_activity = time.monotonic()

        def send_rgb(key, color):
            ws.send(json.dumps({"type": "set_rgb", "key": key, "color": color}))

        try:
            while True:
                try:
                    msg = ws.recv()
                except websocket.WebSocketTimeoutException:
                    msg = None
                except Exception as e:
                    log(f"recv error ({e}); reconnecting")
                    break

                dk = None
                if msg:
                    try:
                        d = json.loads(msg)
                        dk = d.get("dualkey") if d.get("type") == "status_update" else None
                    except Exception:
                        dk = None

                if dk is None:
                    # status stream (~every 500ms) still ticks; check idle LED timeout
                    if led_off_after > 0 and not leds_off and \
                       time.monotonic() - last_activity > led_off_after:
                        try:
                            send_rgb("left", 0x000000)
                            send_rgb("right", 0x000000)
                            leds_off = True
                            log(f"LEDs OFF after {led_off_after:.0f}s idle")
                        except Exception as e:
                            log(f"LED off failed: {e}")
                    continue

                cur_l = bool(dk.get("left_key_pressed"))
                cur_r = bool(dk.get("right_key_pressed"))
                activity = cur_l or cur_r

                if activity:
                    last_activity = time.monotonic()
                    if leds_off:
                        try:
                            send_rgb("left", led_left)
                            send_rgb("right", led_right)
                            leds_off = False
                            log("LEDs restored on keypress")
                        except Exception as e:
                            log(f"LED restore failed: {e}")

                # --- STOP chord: both keys ---
                if cur_l and cur_r:
                    if alt_held:
                        send_key_event(VK_LALT, KUP)
                        alt_held = False
                    log("STOP -> Esc")
                    tap_key(VK_ESCAPE)
                    # drain until both released
                    while cur_l or cur_r:
                        try:
                            d = json.loads(ws.recv())
                            inner = d.get("dualkey")
                            if not inner:
                                continue
                            cur_l = bool(inner.get("left_key_pressed"))
                            cur_r = bool(inner.get("right_key_pressed"))
                        except Exception:
                            break
                        if cur_l or cur_r:
                            last_activity = time.monotonic()
                    prev_l, prev_r = False, False
                    continue

                # --- Key1 hold = LAlt ---
                if cur_l and not prev_l:
                    log("ALT DOWN")
                    send_key_event(VK_LALT, KDOWN)
                    alt_held = True
                elif not cur_l and prev_l:
                    log("ALT UP")
                    send_key_event(VK_LALT, KUP)
                    alt_held = False

                # --- Key2 tap = Enter ---
                if cur_r and not prev_r:
                    log("SUBMIT -> Enter")
                    tap_key(VK_RETURN)

                prev_l, prev_r = cur_l, cur_r

        except KeyboardInterrupt:
            log("stopped by user")
            if alt_held:
                send_key_event(VK_LALT, KUP)
            try:
                ws.close()
            except Exception:
                pass
            return
        finally:
            if ws is not None:
                try:
                    ws.close()
                except Exception:
                    pass
            if alt_held:
                send_key_event(VK_LALT, KUP)
        time.sleep(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("stopped")
