# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Arithmetic on owner identifiers and sizes only. No original request or object data."""
import sys

PROGRAM = r'''
def measure(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 8 or length(s) > 32776 or (length(s) & 15) != 8:
        return INVALID
    if length(w) < 49152 or length(o) < 72:
        return INVALID
    quota = load_word(s,0)
    if quota > 4194288:
        return INVALID
    at = 8
    live = 0
    peak = 0
    count = 0
    used = 0
    nonempty = 0
    top = 0
    physical = 0
    high = 0
    released = 0
    while at < length(s):
        op = load_word(s,at)
        value = load_word(s,at+8)
        if op == 0:
            if value > quota-used:
                store_word(o,48,physical)
                store_word(o,56,high)
                store_word(o,64,released)
                return report(o,used,peak,count,nonempty,live,count+1)
            store_word(w,count*24,value)
            store_word(w,count*24+8,top)
            store_word(w,count*24+16,1)
            count = count+1
            top = count
            physical = physical+value
            if physical > high:
                high = physical
            if value != 0:
                nonempty = nonempty+1
            used = used+value
            live = live+value
            if live > peak:
                peak = live
        elif op == 1:
            if value == 0 or value > count:
                return INVALID
            if load_word(w,(value-1)*24+16) != 1:
                return INVALID
            live = live-load_word(w,(value-1)*24)
            store_word(w,(value-1)*24+16,0)
            rewind = top
            while rewind != 0:
                slot = (top-1)*24
                if load_word(w,slot+16) == 1:
                    rewind = 0
                else:
                    length_back = load_word(w,slot)
                    physical = physical-length_back
                    released = released+length_back
                    top = load_word(w,slot+8)
                    rewind = top
        else:
            return INVALID
        if live > physical or physical > used or physical+released != used:
            return INVALID
        at = at+16
    i = 0
    while i < count:
        if load_word(w,24*i+16) != 0:
            return INVALID
        i = i+1
    if top != 0 or physical != 0:
        return INVALID
    store_word(o,48,physical)
    store_word(o,56,high)
    store_word(o,64,released)
    return report(o,used,peak,count,nonempty,live,0)

def report(o:mutbuf,used:u64,peak:u64,count:u64,nonempty:u64,live:u64,denied:u64) -> u64:
    store_word(o,0,used)
    store_word(o,8,peak)
    store_word(o,16,count)
    store_word(o,24,nonempty)
    store_word(o,32,live)
    store_word(o,40,denied)
    return 72
'''


def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    return render(text=PROGRAM,module="selfhost_exec")
