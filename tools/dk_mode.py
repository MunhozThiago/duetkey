"""
Chain DualKey mode switcher.

  mode1 : AI companion - custom mapping (Key1=LAlt hold, Key2=Enter),
          daemon running to synthesise keystrokes + Esc chord + LED auto-off
  mode2 : page turner  - factory preset #10 (Key1=PgUp, Key2=PgDn),
          daemon stopped; use over BLE with any paired host

Usage: python dk_mode.py mode1|mode2 [--host 192.168.1.178] [--no-daemon-toggle]
"""
import argparse, json, subprocess, sys, time
import websocket

HOST_DEFAULT = "192.168.1.178"

def apply_device_mode(host, mode):
    ws = websocket.create_connection(f"ws://{host}/ws", timeout=10)
    ws.settimeout(3)
    ws.send(json.dumps({"type": "get_status"}))
    dk = None
    try:
        while True:
            d = json.loads(ws.recv())
            if d.get("type") == "status_update":
                dk = d["dualkey"]
                break
    except Exception:
        pass
    print("before:", {k: dk.get(k) for k in
          ("current_key_mapping", "custom_mapping_enabled",
           "custom_left_action", "custom_right_action",
           "usb_mapping_enabled", "ble_mapping_enabled")} if dk else "no status")

    if mode == "mode1":
        ws.send(json.dumps({
            "type": "set_custom_mapping", "enabled": True,
            "left_key":  {"action_type": 0, "modifier": 4, "keycode": 0, "text": ""},
            "right_key": {"action_type": 0, "modifier": 0, "keycode": 40, "text": ""},
        }))
    else:  # mode2 - factory preset 10: PgUp / PgDn
        ws.send(json.dumps({"type": "set_hid_mapping", "mapping_index": 10}))
        ws.send(json.dumps({"type": "set_custom_mapping", "enabled": False}))
    # make sure both output paths stay enabled
    ws.send(json.dumps({"type": "set_key_mapping_switch", "mapping_type": "usb", "enabled": True}))
    ws.send(json.dumps({"type": "set_key_mapping_switch", "mapping_type": "ble", "enabled": True}))
    time.sleep(0.8)

    ws.send(json.dumps({"type": "get_status"}))
    try:
        while True:
            d = json.loads(ws.recv())
            if d.get("type") == "status_update":
                dk = d["dualkey"]
                break
    except Exception:
        pass
    ws.close()
    print("after :", {k: dk.get(k) for k in
          ("current_key_mapping", "custom_mapping_enabled",
           "custom_left_action", "custom_right_action",
           "usb_mapping_enabled", "ble_mapping_enabled")} if dk else "no status")
    return dk

def daemon_running():
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
         "Where-Object { $_.CommandLine -match 'dk_ai_daemon' } | "
         "Select-Object -ExpandProperty ProcessId"],
        capture_output=True, text=True)
    pids = [p for p in out.stdout.split() if p.strip().isdigit()]
    return [int(p) for p in pids]

def stop_daemon():
    pids = daemon_running()
    for pid in pids:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                       capture_output=True)
        print(f"daemon stopped (PID {pid})")
    if not pids:
        print("daemon not running")

def start_daemon(host):
    if daemon_running():
        print("daemon already running")
        return
    subprocess.Popen(
        ["python", r"C:\Users\HOMELAB\Code\dual-key\dk_ai_daemon.py",
         "--host", host, "--led-off-after", "60"],
        creationflags=0x08000000,  # DETACHED
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    print("daemon started:", daemon_running())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["mode1", "mode2"])
    ap.add_argument("--host", default=HOST_DEFAULT)
    ap.add_argument("--no-daemon-toggle", action="store_true")
    args = ap.parse_args()

    print(f"== applying {args.mode} on {args.host} ==")
    apply_device_mode(args.host, args.mode)

    if args.no_daemon_toggle:
        return
    if args.mode == "mode1":
        start_daemon(args.host)
    else:
        stop_daemon()

    if args.mode == "mode2":
        print("\nMode 2 active: Key1=PgUp, Key2=PgDn.")
        print("Pair/connect BLE host 'DualKey-A03C' (Windows: Settings > Bluetooth,")
        print("confirm the pairing prompt). Then test in a PDF/browser/slides.")

if __name__ == "__main__":
    main()
