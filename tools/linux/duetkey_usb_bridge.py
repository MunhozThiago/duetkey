#!/usr/bin/env python3
import glob, os, struct, subprocess, time
HEX=os.path.expanduser("~/.local/bin/hex")
def find():
    for p in glob.glob("/dev/input/by-id/*DualKey*event-kbd"):
        return os.path.realpath(p)
    return None
while True:
    dev=find()
    if not dev:
        time.sleep(2); continue
    try:
        f=open(dev,"rb")
    except OSError:
        time.sleep(2); continue
    while True:
        data=f.read(24)
        if not data: break
        sec,usec,typ,code,val=struct.unpack("qqHHI",data)
        if typ==1 and code==56:  # KEY_LEFTALT
            if val==1: subprocess.Popen([HEX,"dictation","start"])
            elif val==0: subprocess.Popen([HEX,"dictation","stop"])
