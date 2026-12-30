# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the HIA chunk scanner from the repository Builder, outside the startup path."""
from pathlib import Path
import sys

# Each invocation consumes bytes through one LF or through the available chunk.
# s is at most 65536 bytes. o retains the current incomplete request, with phase in byte 0.
# w stores four u64 words: bytes consumed, carry length, negotiated phase, EOF/oversize flag.
PROGRAM = r'''
def scan(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > 65536 or length(o) < 262146 or length(w) < 32:
        return INVALID
    at = load_word(w,0)
    n = load_word(w,8)
    phase = load_word(w,16)
    if at > length(s) or n > 262145 or phase > 2 or load_word(w,24) != 0:
        return INVALID
    if n == 0:
        store(o,0,phase)
        n = 1
    while at < length(s):
        c = byte(s,at)
        at = at+1
        store(o,n,c)
        n = n+1
        if c == 10 or n == 262146:
            store_word(w,0,at)
            store_word(w,8,0)
            if n == 262146:
                store_word(w,24,1)
            return n
    if length(s) == 0:
        store_word(w,24,1)
        if n > 1:
            return n
        return 0
    store_word(w,0,0)
    store_word(w,8,n)
    return 0
'''


def source(root):
    sys.path[:0] = [str(root/"experiments/hia_a64_self"),str(root)]
    from author import source
    return source(text=PROGRAM,module="selfhost_exec")


if __name__ == "__main__":
    raw = source(Path(sys.argv[1]).resolve())
    if raw != Path(__file__).with_name("scanner.hepta.inc").read_bytes():
        raise ValueError("scanner differs")
