import json, sys, time
import websocket

HOST = sys.argv[1] if len(sys.argv) > 1 else "192.168.1.178"

def get_one_status(ws, wait_s=2.0):
    ws.settimeout(wait_s)
    try:
        while True:
            msg = ws.recv()
            d = json.loads(msg)
            if d.get("type") == "status_update":
                return d["dualkey"]
    except Exception as e:
        print("status recv:", e)
        return None

def show(label, dk):
    if not dk:
        print(label, ": <no status>"); return
    print(f"{label}: custom_enabled={dk.get('custom_mapping_enabled')} "
          f"left={dk.get('custom_left_action')} right={dk.get('custom_right_action')} "
          f"preset={dk.get('current_key_mapping')} usb_en={dk.get('usb_mapping_enabled')} "
          f"ble_en={dk.get('ble_mapping_enabled')} usb_conn={dk.get('usb_connected')} "
          f"ble_conn={dk.get('bluetooth_connected')} batt={dk.get('battery_percentage')}%")

ws = websocket.create_connection(f"ws://{HOST}/ws", timeout=10)
ws.send(json.dumps({"type": "get_status"}))
show("BEFORE", get_one_status(ws))

msg = {
    "type": "set_custom_mapping",
    "enabled": True,
    "left_key":  {"action_type": 0, "modifier": 0x04, "keycode": 0,  "text": ""},  # LAlt only
    "right_key": {"action_type": 0, "modifier": 0,    "keycode": 0x28, "text": ""},  # Enter
}
print("SENDING:", json.dumps(msg))
ws.send(json.dumps(msg))
time.sleep(1.0)
ws.send(json.dumps({"type": "get_status"}))
after = get_one_status(ws)
show("AFTER ", after)
ws.close()

ok = (after and after.get("custom_mapping_enabled") is True
      and after.get("custom_left_action", {}).get("modifier") == 4
      and after.get("custom_left_action", {}).get("keycode") == 0
      and after.get("custom_right_action", {}).get("keycode") == 40)
print("\nRESULT:", "OK - Mode 1 custom mapping applied (Key1=LAlt, Key2=Enter)" if ok else "CHECK FAILED - see above")
sys.exit(0 if ok else 1)
