import json, sys, time
try:
    import websocket  # websocket-client
except ImportError:
    print("NO websocket-client module"); sys.exit(2)

host = sys.argv[1] if len(sys.argv) > 1 else "192.168.1.178"
ws = websocket.create_connection(f"ws://{host}/ws", timeout=10)
print("connected to ws://%s/ws" % host)
ws.send(json.dumps({"type": "get_status"}))
deadline = time.time() + 12
seen = []
best = None
while time.time() < deadline:
    try:
        msg = ws.recv()
    except Exception as e:
        print("recv end:", type(e).__name__, e); break
    if not msg:
        continue
    print(f"--- msg {len(msg)} chars ---")
    print(msg[:4000])
    seen.append(msg)
    try:
        d = json.loads(msg)
        if isinstance(d, dict) and len(str(d)) > len(str(best or "")):
            best = d
    except Exception:
        pass
    # if we got a big status payload, one more short drain then stop
    if best and len(str(best)) > 500 and time.time() > deadline - 8:
        pass
ws.close()
if best:
    out = r"C:\Users\HOMELAB\Code\dual-key\dk-status.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(best, f, ensure_ascii=False, indent=2)
    print("\nsaved largest JSON payload to", out)
    print("top-level keys:", list(best.keys()))
print("total messages:", len(seen))
