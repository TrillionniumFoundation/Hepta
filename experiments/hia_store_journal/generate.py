"""Author the HIA request and readback program for a private Store journal."""
from pathlib import Path
import runpy
import sys

ROOT = Path(sys.argv[1]).resolve(strict=True)
author = runpy.run_path(str(ROOT / "experiments/hia_direct_bundle/author.py"))

# Outer frame = action, command, tool width, tick width, payload width (u64),
# 64-byte hex key, 64-byte hex digest, tool, response, tick and optionally reply.
# Action W produces the command stream. Action V checks the real owner reply.
PROGRAM = """
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 143 or length(s) > 16384 or length(o) < 16384:
        return 4294967295
    action = byte(s,0)
    cmd = byte(s,1)
    tool = byte(s,2)
    tick = byte(s,3)
    width = load_word(s,4)
    if cmd != 73 and cmd != 81 and cmd != 82:
        return 4294967295
    if tool < 5 or tool > 40 or tick < 1 or tick > 19 or width < 1 or width > 2048:
        return 4294967295
    raw = 140+tool+width+tick
    if length(s) < raw:
        return 4294967295
    i = 12
    while i < 140:
        d = byte(s,i)
        if d < 48 or d > 102 or (d > 57 and d < 97):
            return 4294967295
        i = i+1
    if byte(s,140) != 104 or byte(s,141) != 105 or byte(s,142) != 97 or byte(s,143) != 95:
        return 4294967295
    i = 144
    while i < 140+tool:
        d = byte(s,i)
        if d != 95 and (d < 97 or d > 122):
            return 4294967295
        i = i+1
    i = 140+tool
    while i < 140+tool+width:
        d = byte(s,i)
        if d < 32 or d > 126:
            return 4294967295
        i = i+1
    i = raw-tick
    if tick > 1 and byte(s,i) == 48:
        return 4294967295
    while i < raw:
        d = byte(s,i)
        if d < 48 or d > 57:
            return 4294967295
        i = i+1
    n = 137+tool+width+tick
    if action == 87 and length(s) == raw:
        return emit(s,o,cmd,tool,width,tick,n)
    if action != 86 or length(s) < raw+720:
        return 4294967295
    return inspect(s,o,cmd,tool,width,tick,n,raw)

def command(o:mutbuf,p:u64,r:u64,k:u64,t:u64,n:u64) -> u64:
    store_word(o,p,@COMMAND@)
    store_word(o,p+8,1)
    store_word(o,p+16,r)
    store_word(o,p+24,k)
    store_word(o,p+32,t)
    store_word(o,p+40,n)
    return p+48

def cell(o:mutbuf,p:u64,at:u64,n:u64) -> u64:
    store_word(o,p,3)
    store_word(o,p+8,at)
    store_word(o,p+16,n)
    return p+24

def emit(s:readbuf,o:mutbuf,cmd:u64,t:u64,r:u64,u:u64,n:u64) -> u64:
    p = 0
    req = 1
    finish = 3
    if cmd != 81:
        p = command(o,p,1,27,1,184+n)
        store_word(o,p,@INS@)
        store_word(o,p+8,1)
        store_word(o,p+16,6)
        store_word(o,p+24,0)
        store_word(o,p+32,6)
        p = cell(o,p+40,184,64)
        p = cell(o,p,248,64)
        p = cell(o,p,312,t)
        p = cell(o,p,312+t,9)
        p = cell(o,p,321+t,r)
        p = cell(o,p,321+t+r,u)
        p = move(s,o,12,p,128+t)
        store_word(o,p,@COMPLETE@)
        store(o,p+8,100)
        p = move(s,o,140+t,p+9,r+u)
        req = 2
        if cmd == 73:
            finish = 2
    p = command(o,p,req,27,12,120)
    store_word(o,p,@QPA@)
    store_word(o,p+8,1)
    store_word(o,p+16,1)
    store_word(o,p+24,120)
    p = cell(o,p+32,56,64)
    p = move(s,o,12,p,64)
    return command(o,p,req+1,finish,0,0)

def validack(s:readbuf,p:u64,req:u64,k:u64,e:u64,n:u64,g:u64) -> u64:
    if load_word(s,p) != @ACK@ or load_word(s,p+8) != 1:
        return 0
    if load_word(s,p+16) != req or load_word(s,p+24) != k or load_word(s,p+32) != e:
        return 0
    if load_word(s,p+40) != n or load_word(s,p+48) != g:
        return 0
    if load_word(s,p+56) != 0 or load_word(s,p+72) != 0:
        return 0
    return 1

def segment(s:readbuf,p:u64,k:u64,id:u64,offset:u64,n:u64,found:u64) -> u64:
    if load_word(s,p) != @RF@ or load_word(s,p+8) != k or load_word(s,p+16) != 4:
        return 0
    if load_word(s,p+24) != id or load_word(s,p+32) != offset or load_word(s,p+40) != n:
        return 0
    if load_word(s,p+48) != found or load_word(s,p+56) != 0:
        return 0
    return 1

def validcell(s:readbuf,p:u64,at:u64,n:u64) -> u64:
    if load_word(s,p) != 3 or load_word(s,p+8) != at or load_word(s,p+16) != n:
        return 0
    return 1

def matches(s:readbuf,p:u64,n:u64,t:u64,r:u64,u:u64) -> u64:
    if load_word(s,p) != @ROW@ or load_word(s,p+8) != 1 or load_word(s,p+16) != 4 or load_word(s,p+24) != 6:
        return 0
    if validcell(s,p+32,176,64) == 0 or validcell(s,p+56,240,64) == 0 or validcell(s,p+80,304,t) == 0:
        return 0
    if validcell(s,p+104,304+t,9) == 0 or validcell(s,p+128,313+t,r) == 0 or validcell(s,p+152,313+t+r,u) == 0:
        return 0
    if load_word(s,p+304+t) != @COMPLETE@ or byte(s,p+312+t) != 100:
        return 0
    i = 0
    while i < 128+t:
        if byte(s,12+i) != byte(s,p+176+i):
            return 0
        i = i+1
    i = 0
    while i < r+u:
        if byte(s,140+t+i) != byte(s,p+313+t+i):
            return 0
        i = i+1
    return 1

def inspect(s:readbuf,o:mutbuf,cmd:u64,t:u64,r:u64,u:u64,n:u64,raw:u64) -> u64:
    g = load_word(s,raw+48)
    if g > 9223372036854775806 or validack(s,raw,0,0,0,0,g) == 0 or load_word(s,raw+64) != 0:
        return 4294967295
    writes = 0
    req = 1
    finish = 3
    p = raw+80
    expected = 0
    outcome = 4
    if cmd != 81:
        if cmd == 73:
            finish = 2
        if load_word(s,p+32) == 22:
            if validack(s,p,1,27,22,0,g) == 0 or load_word(s,p+64) != 0:
                return 4294967295
            outcome = 2
        else:
            expected = load_word(s,p+64)
            if expected == 0 or validack(s,p,1,27,0,1,g+1) == 0:
                return 4294967295
            writes = 1
            outcome = 3
            if cmd == 73:
                outcome = 1
        p = p+80
        req = 2
    seen = 0
    extent = 0
    if load_word(s,p+8) == 1:
        extent = n+176
        if length(s) < p+960+extent:
            return 4294967295
        id = load_word(s,p+24)
        if id == 0 or (expected != 0 and expected != id):
            return 4294967295
        if segment(s,p,1,id,0,128,1) == 0 or load_word(s,p+64) != @INDEX@:
            return 4294967295
        if segment(s,p+192,2,id,0,extent,1) == 0 or matches(s,p+256,n,t,r,u) == 0:
            return 4294967295
        if segment(s,p+256+extent,3,id,extent,0,1) == 0:
            return 4294967295
        seen = 1
        p = p+320+extent
    else:
        if cmd != 81:
            return 4294967295
        outcome = 5
    if length(s) < p+640 or segment(s,p,4,0,extent,416,seen) == 0:
        return 4294967295
    if load_word(s,p+448) != 9 or load_word(s,p+456) != 63 or load_word(s,p+464) != seen or load_word(s,p+472) != seen:
        return 4294967295
    p = p+480
    if validack(s,p,req,27,0,writes,g+writes) == 0 or load_word(s,p+64) != 0:
        return 4294967295
    p = p+80
    after = g
    if outcome == 1:
        if length(s) != p+336 or load_word(s,p) != @WAL@ or load_word(s,p+8) != 1:
            return 4294967295
        if load_word(s,p+16) != g or load_word(s,p+24) != g+1:
            return 4294967295
        after = g+1
        p = p+256
    if length(s) != p+80 or validack(s,p,req+1,finish,0,writes,after) == 0 or load_word(s,p+64) != 0:
        return 4294967295
    store_word(o,0,outcome)
    store_word(o,8,g)
    store_word(o,16,after)
    return 24
"""

for key, magic in {
    "COMMAND":"HIATCM01", "INS":"HIAINS01", "COMPLETE":"complete",
    "QPA":"HIAQPA01", "ACK":"HIATXR01", "RF":"HIAQRF01",
    "ROW":"HIAROW01", "INDEX":"HIAIXLF1", "WAL":"HIAWTA01",
}.items():
    PROGRAM = PROGRAM.replace("@" + key + "@", str(int.from_bytes(magic.encode("ascii"), "little")))

Path(sys.argv[2]).write_bytes(author["assembly"](PROGRAM + author["COPY"], "selfhost_exec"))
