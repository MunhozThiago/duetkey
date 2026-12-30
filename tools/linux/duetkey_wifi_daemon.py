#!/usr/bin/env python3
"""DuetKey Wi-Fi daemon for Linux: Key1 hold = Hex dictation, Key2 = Enter, both = cancel."""
import fcntl, json, os, struct, subprocess, time
import websocket
HEX=os.path.expanduser("~/.local/bin/hex")
HOST=os.environ.get("DUETKEY_HOST","192.168.1.178")
def hexcmd(a): subprocess.Popen([HEX,"dictation",a])
class EnterKey:
    def __init__(self):
        self.fd=None
    def ensure(self):
        if self.fd is not None: return True
        try:
            fd=os.open("/dev/uinput",os.O_WRONLY)
            fcntl.ioctl(fd,0x40045564,1)
            fcntl.ioctl(fd,0x40045565,28)
            setup=struct.pack("HHHH80sI",3,0x303a,0x8000,1,b"duetkey-enter",0)
            fcntl.ioctl(fd,0x405c5503,setup)
            fcntl.ioctl(fd,0x5501)
            time.sleep(0.3)
            self.fd=fd
            print("teclado virtual listo",flush=True)
            return True
        except OSError as e:
            print("enter no disponible",e,flush=True)
            return False
    def tap(self):
        if not self.ensure(): return
        for val in (1,0):
            os.write(self.fd,struct.pack("qqHHi",0,0,1,28,val))
            os.write(self.fd,struct.pack("qqHHi",0,0,0,0,0))
            time.sleep(0.05)
        print("enter ok",flush=True)
enter=EnterKey(); enter.ensure()
while True:
    try:
        ws=websocket.create_connection(f"ws://{HOST}/ws",timeout=10)
        ws.settimeout(1); ws.ping_timeout=5
        ws.send(json.dumps({"type":"get_status"}))
        print("conectado",flush=True)
    except Exception as e:
        print("reintento",e,flush=True); time.sleep(3); continue
    prev_l=prev_r=False
    try:
        while True:
            try: msg=ws.recv()
            except websocket.WebSocketTimeoutException: continue
            d=json.loads(msg)
            dk=d.get("dualkey") if d.get("type")=="status_update" else None
            if not dk: continue
            cur_l=bool(dk.get("left_key_pressed")); cur_r=bool(dk.get("right_key_pressed"))
            if cur_l and cur_r and not (prev_l and prev_r):
                hexcmd("cancel")
            elif cur_l and not prev_l:
                hexcmd("start")
            elif prev_l and not cur_l:
                hexcmd("stop")
            elif cur_r and not prev_r and not cur_l:
                enter.tap()
            prev_l,prev_r=cur_l,cur_r
    except Exception as e:
        print("desconectado",e,flush=True); time.sleep(3)
