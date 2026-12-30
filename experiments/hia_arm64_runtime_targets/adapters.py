# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate the HIA adapters from their fixed, independently replayed predecessors."""
from hashlib import sha256
from pathlib import Path
import sys

# One contiguous run of u32 parameters following x0..x7, with 8-byte
# AAPCS64 slots in the input. A high-frame local address is not a formal.
CHECK = """
def arguments(s:readbuf,pos:u64,limit:u64,pages:u64) -> u64:
    if pos+76 > limit:
        return 0
    if (load_word(s,pos+64) & 4294967295) != (0x914003ec | (pages << 10)):
        return 0
    i = 0
    while i < 8:
        low = 0xd3407c00+33*i
        high = 0xf90203e0+2049*i
        if load_word(s,pos+68+i*8) != (low | (high << 32)):
            return INVALID
        i = i+1
    first = pos+68
    cur = first
    index = 0
    while cur+8 <= limit:
        low = 0xb9400188+2048*index
        high = 0xf90243e8+2048*index
        if load_word(s,cur+64) != (low | (high << 32)):
            if index == 0 or index > 120:
                return INVALID
            return cur
        cur = cur+8
        index = index+1
    return INVALID

def arena(s:readbuf,pos:u64,limit:u64) -> u64:
    if pos+44 > limit:
        return 0
    if load_word(s,pos+72) != 0xf100058cf90003fe:
        return 0
    if load_word(s,pos+80) != 0x910043ea54ffffa1:
        return 0
    if load_word(s,pos+88) != 0x94000004915003eb:
        return 0
    if load_word(s,pos+96) != 0x915003fff94003fe:
        return 0
    return choose((load_word(s,pos+104) & 4294967295) == 0xd65f03c0,1,0)
"""


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def mobile(text):
    text = once(text, "    pos = 0\n    dest = 0", """    pos = 0
    dest = 0
    stack_begin = 0
    stack_end = 0""")
    text = once(text, "        if pair == 0xf90003fed14007ff:", """        if pair == 0xd14007ffd280800c:
            if kind != 2 or arena(s,pos,size) != 1:
                return 0
            store_word(o,start+dest,pair)
            store_word(o,start+dest+8,0xf100058ca9007bfd)
            store_word(o,start+dest+16,0x910003fd54ffffa1)
            pos = pos+20
            dest = dest+24
        elif pair == 0xf90003fed14007ff:
            begin = pos""")
    text = once(text, "            store_word(o,start+dest,0x910003fd)", """            if start == 320:
                stack_end = arguments(s,pos,size,(pos-begin) >> 3)
                if stack_end == INVALID:
                    return 0
                stack_begin = pos+68
            store_word(o,start+dest,0x910003fd)""")
    text = once(text, "            store_word(o,start+dest,value)", """            if pos >= stack_begin and pos < stack_end and ((pos-stack_begin) & 7) == 0:
                value = 0xb9400188 | (((pos-stack_begin) >> 3) << 10)
            store_word(o,start+dest,value)""")
    text = once(text, "if entry != 0x910003fda9bf7bfd and entry != 0xf90003fed14007ff:",
                "if entry != 0x910003fda9bf7bfd and entry != 0xf90003fed14007ff and entry != 0xd14007ffd280800c:")
    return text+CHECK


def windows(text):
    # The Darwin entry binder's five unused patch slots are not part of this Linux tool.
    text = text[:text.index("def stub0")]
    text = once(text, "        if pair == 0x910003fda9bf7bfd or pair == 0xf90003fed14007ff:", """        if pair == 0xd14007ffd280800c:
            if count >= 1024 or mode != 2 or arena(s,pos,size) != 1:
                return 0
            slot = 2097152+32*count
            store_word(w,slot,dest)
            store_word(w,slot+8,0)
            store_word(w,slot+16,ep)
            count = count+1
            store_word(o,140+dest,0x910003fda9bf7bfd)
            store_word(o,148+dest,pair)
            store_word(o,156+dest,0xf100058cf90003ff)
            store_word(o,164+dest,0x54ffffa1)
            dest = dest+28
            pos = pos+20
        elif pair == 0x910003fda9bf7bfd or pair == 0xf90003fed14007ff:""")
    text = once(text, "        elif insn == 0x910003bf or insn == 0xf94003fe:", """            if mode == 2:
                stack = arguments(s,pos,size,pages)
                if stack == INVALID:
                    return 0
                if stack != 0:
                    store_word(o,140+dest,0x910043ac)
                    pos = pos+4
                    dest = dest+4
        elif insn == 0x910003bf or insn == 0xf94003fe:""")
    text = once(text, "                if insn != 0xf94003fe", """                if amount == 0:
                    amount = 1024
                if insn != 0xf94003fe""")
    for name in ("entry", "pair"):
        old = f"if {name} != 0x910003fda9bf7bfd and {name} != 0xf90003fed14007ff:"
        text = once(text, old, old[:-1]+f" and {name} != 0xd14007ffd280800c:")
    return text+CHECK


def source(root, prior, win, part):
    sys.path[:0] = [str(prior), str(win), str(root/"experiments/hia_a64_self"), str(root)]
    for f, pin in [(prior/"driver.py", "01c791f8a03707e974e711fb35c7da75d84525d58207c7eeaae6f3cb8bfce0c1"),
                   (win/"author_windows.py", "467846157a3318250fc0791af8cc286c03df27a917f0416be031e4aeb38e6fba")]:
        if sha256(f.read_bytes()).hexdigest() != pin:
            raise ValueError(f.name)
    import driver
    import author_windows
    from author import source as render
    if part == "windows":
        program = windows(author_windows.PROGRAM)
    elif part == "driver":
        program = mobile(driver.PROGRAM.replace("LISTING", driver.listing()))
    else:
        raise ValueError(part)
    return render(text=program, module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(source(*(Path(p).resolve(strict=True) for p in sys.argv[1:4]), sys.argv[4]))
