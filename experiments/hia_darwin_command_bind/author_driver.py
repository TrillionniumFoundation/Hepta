# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA command/alias extension to the standard platform driver."""
import difflib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import DATA, TEXT, STUBS, layout, need

SIG = b"fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
PROFILES = (SIG, SIG.replace(b"read,write", b"alloc,read,write"),
            SIG.replace(b"write,trap", b"write,alloc,trap"),
            SIG.replace(b"v0:",b"v3129:").replace(b"v1:",b"v3130:").replace(b"v2:",b"v3131:").replace(b"b0",b"b205"))
COMMAND = b"arm64-apple-macos13.cli\n"


def test(raw, pos):
    points = sorted(set(list(range(0,len(raw)-7,8))+[len(raw)-8]))
    return " and ".join(f"load_word(s,{pos}+{i}) == {int.from_bytes(raw[i:i+8], 'little')}"
                        for i in points)


def requests():
    text = f"""    if n > {len(COMMAND)} and {test(COMMAND, 0)}:
        if profile(s,{len(COMMAND)}) != 1:
            return INVALID
        store_word(o,2097152,1)
        return {768+len(COMMAND)}
"""
    for mode, target in enumerate((b"arm64-apple-macos13", b"arm64-apple-ios16.0"), 3):
        head = target+b" f0 8388608 "
        text += f"""    if n > {len(head)+5} and {test(head, 0)}:
        return named(s,o,{len(head)},{mode})
"""
    return text


def extensions():
    text = """\ndef named(s:readbuf,o:mutbuf,start:u64,mode:u64) -> u64:
    if (load_word(s,start-4) >> 32) != 0x5f616968:
        return INVALID
    i = 4
    while start+i < length(s) and byte(s,start+i) != 10:
        x = byte(s,start+i)
        if i >= 63 or (x != 95 and (x < 97 or x > 122) and (x < 48 or x > 57)):
            return INVALID
        i = i+1
    p = start+i+1
    if i < 5 or p >= length(s) or profile(s,p) == 0:
        return INVALID
    store_word(o,2097152,i)
    j = 0
    while j < i:
        store(o,2097160+j,byte(s,start+j))
        j = j+1
    return mode*256+p

def profile(s:readbuf,p:u64) -> u64:
    if p+96 >= length(s) or load_word(s,p) != 0x2e6d73612d616968:
        return 0
    if byte(s,p+8) != 118 or byte(s,p+9) != 49 or byte(s,p+10) != 32:
        return 0
    i = p+11
    while i < length(s) and byte(s,i) != 10:
        if i-p > 255:
            return 0
        i = i+1
    pos = i+1
"""
    for num, sig in enumerate(PROFILES, 1):
        text += f"""    if pos+{len(sig)} <= length(s) and {test(sig, 'pos')}:
        return {num}
"""
    return text+"    return 0\n"


def command(older):
    fields = layout(older).layout(0)
    words = json.loads((HERE/"entry.json").read_bytes())
    start = TEXT+4*len(words)
    text = f"""
def executable(s:readbuf,o:mutbuf,w:mutbuf,size:u64) -> u64:
    if size > {STUBS-start} or load_word(s,64) != 0x910003fda9bf7bfd:
        return INVALID
    if code(s,o,w,size,{start}) != size or calls(s,o,w,size,{start}) != 1:
        return INVALID
"""
    for off, raw in fields.items():
        for i in range(0, len(raw), 8):
            at = off+i
            value = int.from_bytes(raw[i:i+8], "little")
            if at == 216:
                need(value == 0, "text length")
                text += f"    store_word(o,{at},size+{4*len(words)})\n"
            elif value:
                text += f"    store_word(o,{at},{value})\n"
    text += f"    startup(o)\n    return {DATA+len(fields[DATA])}\n\ndef startup(o:mutbuf) -> u64:\n"
    for i, word in enumerate(words):
        text += f"    word(o,{TEXT+4*i},{word})\n"
    return text+"    return 1\n"


ELIGIBLE = """    mark = load_word(o,2097152)
    if mark != 0:
        if mode < 3 or names+4 > sh or (load_word(s,names) & 4294967295) != 0x306600:
            return INVALID
        if load_word(s,sym+24) != 0x1000200000001 or load_word(s,sym+32) != 0:
            return INVALID
        if (load_word(s,sh+168) >> 32)*24 != used:
            return INVALID
        if mark == 1:
            return executable(s,o,w,size)
        if mark < 5 or mark > 63:
            return INVALID
"""

ALIAS = """    if extra != 0:
        if loc != count or dst+16 != strings or cur+2+extra > 1048576:
            return INVALID
        store_word(o,dst,(cur-strings) | (15 << 32) | (1 << 40))
        store_word(o,dst+8,0)
        store(o,cur,95)
        h = 0
        while h < extra:
            store(o,cur+1+h,byte(o,2097160+h))
            h = h+1
        cur = cur+2+extra
        count = count+1
"""


def render(root, older, rt):
    sys.path[:0] = [str(rt), str(root/"experiments/hia_arm64_targets"),
                    str(root/"experiments/hia_a64_self"), str(root)]
    import adapters
    import driver
    from author import source
    once = adapters.once
    prior = adapters.mobile(driver.PROGRAM.replace("LISTING", driver.listing()))
    saved = (rt/"driver.hepta.inc").read_bytes()
    need(source(text=prior,module="selfhost_exec") == saved, "driver source")
    query = requests()+driver.listing()
    text = adapters.mobile(driver.PROGRAM.replace("LISTING",query))
    text = once(text, "    start = choose(mode", ELIGIBLE+"    start = choose(mode")
    text = once(text, "    loc = 0\n    cur = strings", """    extra = load_word(o,2097152)
    if extra != 0:
        strings = strings+16
    loc = 0
    cur = strings""")
    text = once(text, "        origin = j", """        origin = j
        same = choose(extra == 0,0,1)""")
    text = once(text, "            store(o,cur,byte(s,j))", """            if j-origin < extra and byte(s,j) != byte(o,2097160+j-origin):
                same = 0
            store(o,cur,byte(s,j))""")
    text = once(text, "        if j == origin", """        if same == 1 and j-origin == extra:
            return INVALID
        if j == origin""")
    text = once(text, "    used = (cur+7)", ALIAS+"    used = (cur+7)")
    result = source(text=text+extensions()+command(older),module="selfhost_exec")
    return b"".join(difflib.diff_bytes(difflib.unified_diff,saved.splitlines(True),
                    result.splitlines(True),b"a/driver",b"b/driver",n=0))


if __name__ == "__main__":
    sys.stdout.buffer.write(render(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
