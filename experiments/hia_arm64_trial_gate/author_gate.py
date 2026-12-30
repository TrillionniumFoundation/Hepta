# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional generator for the fixed-format two-schedule HIA trial checker."""
from pathlib import Path
import sys

CODE = """
def assess(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 6160 or length(o) < 152:
        return BAD
    if load_word(s,0) != HEADER:
        return BAD
    margin = load_word(s,8)
    if margin < 50000 or margin > 999999:
        return BAD
    at = 16
    result = 24
    mask = 0
    group = 0
    while group < 4:
        link = 0
        total = 0
        accept = 1
        while link < 4:
            row = 0
            wins = 0
            while row < 24:
                if load_word(s,at) != link:
                    return BAD
                times = load_word(s,at+8)
                trial = times & 4294967295
                prior = times >> 32
                if trial == 0 or prior == 0:
                    return BAD
                if trial*1000000 <= prior*(1000000-margin):
                    wins = wins+1
                at = at+16
                row = row+1
            store_word(o,result,wins)
            result = result+8
            total = total+wins
            if wins < 13:
                accept = 0
            link = link+1
        if total >= 64 and accept == 1:
            mask = mask | (1 << group)
        group = group+1
    store_word(o,0,OUT)
    store_word(o,8,margin)
    store_word(o,16,mask)
    return 152
"""


def generate(root):
    sys.path[:0] = [str(root/'experiments'/'hia_a64_self'), str(root)]
    from author import source
    code = CODE.replace("BAD","4294967295").replace("HEADER",str(int.from_bytes(b"HIATRL01","little")))
    code = code.replace("OUT",str(int.from_bytes(b"HIAWIN01","little")))
    return source(text=code,module="selfhost_exec")


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
