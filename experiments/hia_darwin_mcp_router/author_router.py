# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA module offline. Runtime parsing, schema and admission live in router.hepta.inc."""
from hashlib import sha256
from pathlib import Path
import sys

# One binary phase byte followed by one newline-terminated JSON-RPC frame.
# w[0] decoded arena cursor, w[8] nodes end, w[16] temporary string start.
# Node = parent, key code, key start, key len, type, decoded start, len, raw start, raw end.
# 256 x 72-byte nodes from 128, 16 containers, 262144-byte arena at 65536.
PROGRAM = r'''
def frame(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 1 or length(s) > 262146 or length(o) < 1048576 or length(w) < 1048576:
        return INVALID
    phase = byte(s,0)
    if phase > 2:
        return INVALID
    i = 0
    while i < 88:
        store_word(o,i,0)
        i = i + 8
    store_word(o,0,phase)
    if length(s) > 262145 or length(s) < 2 or byte(s,length(s)-1) != 10:
        return reply(s,o,w,0,32700)
    if parse(s,w) == 0:
        return reply(s,o,w,0,32700)
    return route(s,o,w,phase)

def parse(s:readbuf,w:mutbuf) -> u64:
    store_word(w,0,65536)
    store_word(w,8,128)
    at = 1
    parent = 0
    depth = 0
    mode = 0
    while at != 0:
        at = skip(s,at)
        if parent == 0 and mode == 3:
            return choose(at == length(s)-1,1,0)
        if at >= length(s)-1:
            return 0
        c = byte(s,at)
        end = choose(load_word(w,parent+32) == 1,125,93)
        if parent != 0 and mode != 2 and c == end:
            parent = load_word(w,parent)
            depth = depth - 1
            at = at + 1
            mode = 3
        elif mode == 3:
            if c != 44:
                return 0
            at = at + 1
            mode = 2
        else:
            row = load_word(w,8)
            if row == 18560:
                return 0
            store_word(w,8,row+72)
            store_word(w,row,parent)
            store_word(w,row+8,0)
            store_word(w,row+16,0)
            store_word(w,row+24,0)
            store_word(w,row+40,0)
            store_word(w,row+48,0)
            if parent != 0 and end == 125:
                at = member(s,w,row,at)
                if at == 0 or at >= length(s)-1:
                    return 0
            at = value(s,w,row,at)
            if at == 0:
                return 0
            if load_word(w,row+32) <= 2:
                depth = depth + 1
                if depth > 16:
                    return 0
                parent = row
                mode = 1
            else:
                mode = 3
    return 0

def skip(s:readbuf,at:u64) -> u64:
    while at < length(s):
        b = byte(s,at)
        if b != 32 and b != 9 and b != 13:
            return at
        at = at + 1
    return at

def member(s:readbuf,w:mutbuf,row:u64,at:u64) -> u64:
    if byte(s,at) != 34:
        return 0
    at = string(s,w,at+1)
    if at == 0:
        return 0
    at = skip(s,at)
    if at >= length(s)-1 or byte(s,at) != 58:
        return 0
    start = load_word(w,16)
    n = load_word(w,0)-start
    p = load_word(w,row)
    prev = p+72
    while prev < row:
        if load_word(w,prev) == p and load_word(w,prev+24) == n:
            if same(w,start,load_word(w,prev+16),n) != 0:
                return 0
        prev = prev+72
    store_word(w,row+8,identify(w,start,n))
    store_word(w,row+16,start)
    store_word(w,row+24,n)
    return skip(s,at+1)

def same(w:mutbuf,a:u64,b:u64,n:u64) -> u64:
    i = 0
    while i < n:
        if byte(w,a+i) != byte(w,b+i):
            return 0
        i = i + 1
    return 1

def value(s:readbuf,w:mutbuf,row:u64,at:u64) -> u64:
    store_word(w,row+56,at)
    c = byte(s,at)
    stop = at+1
    typ = 5
    if c == 123:
        typ = 1
    elif c == 91:
        typ = 2
    elif c == 34:
        stop = string(s,w,at+1)
        if stop == 0:
            return 0
        typ = 3
        store_word(w,row+40,load_word(w,16))
        store_word(w,row+48,load_word(w,0)-load_word(w,16))
    elif c == 116 and at+4 < length(s) and byte(s,at+1) == 114 and byte(s,at+2) == 117 and byte(s,at+3) == 101:
        stop = at+4
    elif c == 110 and at+4 < length(s) and byte(s,at+1) == 117 and byte(s,at+2) == 108 and byte(s,at+3) == 108:
        stop = at+4
    elif c == 102 and at+5 < length(s) and byte(s,at+1) == 97 and byte(s,at+2) == 108 and byte(s,at+3) == 115 and byte(s,at+4) == 101:
        stop = at+5
    else:
        stop = number(s,at)
        if stop == 0:
            return 0
        typ = choose(stop & 1 == 0,4,5)
        stop = stop >> 1
    store_word(w,row+32,typ)
    store_word(w,row+64,stop)
    return stop

def digits(s:readbuf,at:u64) -> u64:
    start = at
    while at < length(s) and byte(s,at) >= 48 and byte(s,at) <= 57:
        at = at+1
    return choose(at == start,0,at)

def number(s:readbuf,at:u64) -> u64:
    if byte(s,at) == 45:
        at = at+1
    if at >= length(s)-1:
        return 0
    if byte(s,at) == 48:
        at = at+1
    else:
        at = digits(s,at)
        if at == 0:
            return 0
    frac = 0
    if byte(s,at) == 46:
        frac = 1
        at = digits(s,at+1)
        if at == 0:
            return 0
    if byte(s,at) == 69 or byte(s,at) == 101:
        frac = 1
        at = at+1
        if byte(s,at) == 43 or byte(s,at) == 45:
            at = at+1
        at = digits(s,at)
        if at == 0:
            return 0
    return (at << 1) | frac

def string(s:readbuf,w:mutbuf,at:u64) -> u64:
    pos = load_word(w,0)
    store_word(w,16,pos)
    while at < length(s):
        c = byte(s,at)
        at = at+1
        if c == 34:
            store_word(w,0,pos)
            return at
        if c < 32:
            return 0
        if c == 92:
            if at >= length(s):
                return 0
            c = byte(s,at)
            at = at+1
            if c == 117:
                c = hex4(s,at)
                at = at+4
                if c >= 55296 and c < 56320:
                    if at+6 > length(s) or byte(s,at) != 92 or byte(s,at+1) != 117:
                        return 0
                    lo = hex4(s,at+2)
                    if lo < 56320 or lo > 57343:
                        return 0
                    c = 65536+((c-55296)<<10)+(lo-56320)
                    at = at+6
                elif c > 65535 or c >= 56320 and c < 57344:
                    return 0
            elif c == 110:
                c = 10
            elif c == 114:
                c = 13
            elif c == 116:
                c = 9
            elif c == 98:
                c = 8
            elif c == 102:
                c = 12
            elif c != 34 and c != 47 and c != 92:
                return 0
        elif c >= 128:
            v = utf(s,at,c)
            if v == 0:
                return 0
            at = at+(v & 7)
            c = v >> 3
        pos = put(w,pos,c)
    return 0

def hex4(s:readbuf,at:u64) -> u64:
    if length(s)-at < 4:
        return INVALID
    n = 0
    i = 0
    while i < 4:
        x = byte(s,at+i)
        if x >= 48 and x <= 57:
            x = x-48
        elif x >= 65 and x <= 70:
            x = x-55
        elif x >= 97 and x <= 102:
            x = x-87
        else:
            return INVALID
        n = (n << 4) | x
        i = i+1
    return n

def utf(s:readbuf,at:u64,first:u64) -> u64:
    if first < 194 or first > 244:
        return 0
    n = choose(first < 224,1,choose(first < 240,2,3))
    if length(s)-at < n:
        return 0
    v = first & (63 >> n)
    i = 0
    while i < n:
        x = byte(s,at+i)
        if x & 192 != 128:
            return 0
        v = (v << 6) | (x & 63)
        i = i+1
    if n == 2 and v < 2048 or n == 3 and v < 65536:
        return 0
    if v > 1114111 or v >= 55296 and v < 57344:
        return 0
    return (v << 3) | n

def put(w:mutbuf,at:u64,v:u64) -> u64:
    if v < 128:
        store(w,at,v)
        return at+1
    if v < 2048:
        store(w,at,192 | (v >> 6))
        at = at+1
    elif v < 65536:
        store(w,at,224 | (v >> 12))
        store(w,at+1,128 | ((v >> 6) & 63))
        at = at+2
    else:
        store(w,at,240 | (v >> 18))
        store(w,at+1,128 | ((v >> 12) & 63))
        store(w,at+2,128 | ((v >> 6) & 63))
        at = at+3
    store(w,at,128 | (v & 63))
    return at+1

def child(w:mutbuf,p:u64,key:u64) -> u64:
    if p == 0 or load_word(w,p+32) != 1:
        return 0
    r = p+72
    count = 0
    while r < load_word(w,8):
        if load_word(w,r) == p:
            if key == 0:
                count = count+1
            elif load_word(w,r+8) == key:
                return r
        r = r+72
    return count

def code(w:mutbuf,row:u64) -> u64:
    if row == 0 or load_word(w,row+32) != 3:
        return 0
    return identify(w,load_word(w,row+40),load_word(w,row+48))

def route(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u64:
    m = child(w,128,2)
    if code(w,child(w,128,1)) != 14 or m == 0 or load_word(w,m+32) != 3:
        return reply(s,o,w,0,32600)
    method = code(w,m)
    tag = child(w,128,4)
    if tag == 0:
        if phase == 1 and method == 16:
            store_word(o,0,2)
        store_word(o,8,1)
        return 88
    t = load_word(w,tag+32)
    if t != 3 and t != 4 or load_word(w,tag+64)-load_word(w,tag+56) > 512:
        return reply(s,o,w,0,32600)
    params = child(w,128,3)
    if params != 0 and load_word(w,params+32) != 1:
        return reply(s,o,w,tag,32602)
    if method == 15 and phase == 0:
        version = child(w,params,13)
        if version == 0 or load_word(w,version+32) != 3:
            return reply(s,o,w,tag,32602)
        stamp = code(w,version)
        store_word(o,0,1)
        return reply(s,o,w,tag,choose(stamp >= 20 and stamp <= 23,stamp,22))
    if method == 17 or phase == 2 and method == 18:
        return reply(s,o,w,tag,method)
    if phase != 2 or method != 19:
        return reply(s,o,w,tag,32601)
    name = child(w,params,5)
    args = child(w,params,6)
    if name == 0 or args == 0 or child(w,params,0) != choose(child(w,params,7) == 0,2,3):
        return reply(s,o,w,tag,32602)
    tool = code(w,name)
    if tool < 24 or tool > 27 or admission(w,args,tool) != 1:
        return reply(s,o,w,tag,19)
    return command(s,o,w,tag,args,tool-22)

def admissible(w:mutbuf,r:u64,limit:u64,ascii:u64) -> u64:
    if r == 0 or load_word(w,r+32) != 3:
        return 0
    n = load_word(w,r+48)
    if n == 0 or n > limit:
        return 0
    i = 0
    while i < n:
        v = byte(w,load_word(w,r+40)+i)
        if v == 0 or (ascii == 1 and v > 127):
            return 0
        i = i+1
    return 1

def admission(w:mutbuf,args:u64,tool:u64) -> u64:
    n = child(w,args,0)
    if tool == 24:
        q = child(w,args,8)
        if n != 1 or admissible(w,q,37,1) != 1:
            return 0
        return guide(w,q)
    if admissible(w,child(w,args,9),65536,0) != 1:
        return 0
    if tool == 25:
        return choose(n == 1,1,0)
    target = code(w,child(w,args,10))
    if n != 3 or target < 28 or target > 33:
        return 0
    if tool == 26:
        profile = code(w,child(w,args,11))
        return choose(profile >= 34 and profile <= 37,1,0)
    return admissible(w,child(w,args,12),4096,1)

def guide(w:mutbuf,q:u64) -> u64:
    c = code(w,q)
    if c >= 38 and c <= 40:
        return 1
    at = load_word(w,q+40)
    n = load_word(w,q+48)
    dispatch = identify(w,at,5)
    if n < 6 or dispatch < 41 or dispatch > 43:
        return 0
    i = 5
    while i < n:
        x = byte(w,at+i)
        if x != 46 and x != 95 and (x < 97 or x > 122) and (x < 48 or x > 57):
            return 0
        i = i+1
    return 1

def command(s:readbuf,o:mutbuf,w:mutbuf,tag:u64,args:u64,kind:u64) -> u64:
    store_word(o,8,kind)
    at = idcopy(s,o,w,tag,88)
    store_word(o,24,at-88)
    key = 8
    while key <= 12:
        field = child(w,args,key)
        if field != 0:
            store_word(o,32+(key-8)*8,load_word(w,field+48))
            at = copy(o,w,at,field)
        key = key+1
    store_word(o,16,at-88)
    begin = at
    if kind == 2:
        at = copy(o,w,at,child(w,args,8))
    else:
        if kind == 4:
            at = copy(o,w,at,child(w,args,11))
            store(o,at,32)
            at = copy(o,w,at+1,child(w,args,10))
            store(o,at,10)
            at = at+1
        at = copy(o,w,at,child(w,args,9))
    store_word(o,72,begin)
    store_word(o,80,at-begin)
    return at

def copy(o:mutbuf,w:mutbuf,at:u64,row:u64) -> u64:
    n = load_word(w,row+48)
    start = load_word(w,row+40)
    i = 0
    while i < n:
        store(o,at+i,byte(w,start+i))
        i = i+1
    return at+n

def idcopy(s:readbuf,o:mutbuf,w:mutbuf,tag:u64,at:u64) -> u64:
    if tag == 0:
        return lit_null(o,at)
    i = load_word(w,tag+56)
    while i < load_word(w,tag+64):
        store(o,at,byte(s,i))
        i = i+1
        at = at+1
    return at

def reply(s:readbuf,o:mutbuf,w:mutbuf,tag:u64,kind:u64) -> u64:
    at = 88
    if kind == 32700:
        at = lit_parse(o,at)
    elif kind == 32600:
        at = lit_request(o,at)
    elif kind == 32601:
        at = lit_method(o,at)
    elif kind == 32602:
        at = lit_params(o,at)
    else:
        at = lit_id(o,at)
    at = idcopy(s,o,w,tag,at)
    if kind >= 32600:
        at = lit_err(o,at)
    else:
        at = lit_result(o,at)
        if kind == 17:
            at = lit_ping(o,at)
        elif kind == 18:
            at = lit_list(o,at)
        elif kind == 19:
            at = lit_tool(o,at)
        elif kind == 20:
            at = lit_a(o,at)
        elif kind == 21:
            at = lit_b(o,at)
        elif kind == 22:
            at = lit_c(o,at)
        else:
            at = lit_d(o,at)
        at = lit_end(o,at)
    store_word(o,16,at-88)
    return at
'''


def constants(agent):
    versions = ["2024-11-05", "2025-03-26", agent.VERSION, "2025-11-25"]
    keys = ["jsonrpc","method","params","id","name","arguments","_meta","query","source","target",
            "profile","plan","protocolVersion","2.0","initialize","notifications/initialized",
            "ping","tools/list","tools/call",*versions,*[t["name"] for t in agent.TOOLS],
            *agent.TARGETS,*agent.PROFILES,"help","targets","demo","find ","near ","spec "]
    if len(keys) != 43:
        raise ValueError("tool shape")
    yield "def identify(w:mutbuf,p:u64,n:u64) -> u64:"
    for i in range(0,len(keys),8):
        yield f"    found = test{i}(w,p,n)"
        yield "    if found != 0:"
        yield "        return found"
    yield "    return 0"
    for i in range(0,len(keys),8):
        yield f"\ndef test{i}(w:mutbuf,p:u64,n:u64) -> u64:"
        for j,key in enumerate(keys[i:i+8],i+1):
            parts = [f"n == {len(key)}"]
            for off in range(0,len(key),8):
                piece = key[off:off+8].encode("ascii")
                mask = (1 << (8*len(piece)))-1
                parts.append(f"load_word(w,p+{off}) & {mask} == {int.from_bytes(piece,'little')}")
            yield "    if "+" and ".join(parts)+":"
            yield f"        return {j}"
        yield "    return 0"
    strings = dict(null=b"null",id=b'{"id":',err=b',"jsonrpc":"2.0"}\n',
                   result=b',"jsonrpc":"2.0","result":',end=b'}\n',ping=b'{}',
                   list=agent.compact(dict(tools=agent.TOOLS)),
                   tool=agent.compact(dict(isError=True,content=[dict(type="text",text=
                       "Request rejected. Check the ABI, source, target, lengths and native tools.")])))
    for name,code in zip(("parse","request","method","params"),(32700,32600,32601,32602)):
        strings[name] = b'{"error":{"code":-'+str(code).encode()+b',"message":"Request rejected"},"id":'
    for name,v in zip("abcd",versions):
        strings[name] = agent.compact(dict(protocolVersion=v,capabilities=dict(tools={}),
                                            serverInfo=dict(name="hia-darwin-syntax",version="1")))
    for name,data in strings.items():
        yield f"\ndef lit_{name}(o:mutbuf,p:u64) -> u64:"
        for start in range(0,len(data),256):
            yield f"    p = chunk_{name}{start}(o,p)"
        yield "    return p"
        for start in range(0,len(data),256):
            yield f"\ndef chunk_{name}{start}(o:mutbuf,p:u64) -> u64:"
            piece = data[start:start+256]
            for off in range(0,len(piece),8):
                yield f"    store_word(o,p+{off},{int.from_bytes(piece[off:off+8],'little')})"
            yield f"    return p+{len(piece)}"


def produce(root,syntax):
    if sha256((syntax/"agent.py").read_bytes()).hexdigest() != (
            "6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70"):
        raise ValueError("schema")
    sys.path[:0] = [str(syntax),str(root/"experiments/hia_a64_self"),str(root)]
    import agent
    from author import source
    return source(text=PROGRAM+"\n"+"\n".join(constants(agent))+"\n",module="selfhost_exec")


if __name__ == "__main__":
    raw = produce(*(Path(v).resolve() for v in sys.argv[1:]))
    if raw != Path(__file__).with_name("router.hepta.inc").read_bytes():
        raise ValueError("HIA source differs")
    print(len(raw),sha256(raw).hexdigest())
