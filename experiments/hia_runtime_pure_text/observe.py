# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Adapted from ../hia_runtime_window_replay/observe.py for 595 and 9.6 MB.

Windowed observation for one pinned, deterministic, in-memory fixture."""
from hashlib import sha256
from pathlib import Path
from struct import pack


WINDOWS = ((0, 5242880), (5242880, 4357120))
STATE = 9600000
OUTPUT = 4096
MAX = 8 << 20
BUILDER = "ffb8d3661143ee3af06f437fef00e07ed821122e3a025010f409ac8edca45666"
SOURCE = "dd34983274ee8ed537fd4903328a6fcaf79cb92b5504251c75558cd461ca6d00"
IMAGE = "34721a59d16e29a3a8bd94c86a4e4461d102172b97de5752e48867fceb6bfd3a"


def digest(data):
    return sha256(data).hexdigest()


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def split(raw, state):
    need(len(state) == STATE, "state")
    ranges = []
    for pos in range(0, STATE, 4096):
        page = state[pos:pos+4096]
        if not page.strip(b"\0"):
            continue
        if ranges and sum(ranges[-1]) == pos:
            ranges[-1][1] += len(page)
        else:
            ranges.append([pos,len(page)])
    payload = bytearray(raw)
    restored = bytearray(STATE)
    for pos, width in ranges:
        payload.extend(state[pos:pos+width])
        restored[pos:pos+width] = payload[-width:]
    need(len(payload) <= MAX and restored == state, "prior extent or restore")
    return bytes(payload), ranges


def describe(size, index, ranges):
    need(index in (0,1) and type(index) is int and 0 <= size <= MAX, "parameters")
    need(len(ranges) <= 2320, "span count")
    last = 0
    sent = size
    desc = bytearray(pack("<QQ",size,index))
    for start, width in ranges:
        sent += width
        need(width >= 1 and start >= last and start+width <= STATE and sent <= MAX, "range")
        last = start+width
        desc.extend(pack("<QQ",start,width))
    return bytes(desc)


def reference(size, index, ranges):
    """Independent layout from the flat borrowed-buffer calling convention."""
    describe(size,index,ranges)
    offset,width = WINDOWS[index]
    hx = bytes.fromhex

    def word(n):
        return pack("<I",n)

    # Keep the packet address. Advance the copy source past the packet.
    pre = hx("57 48 89 fe 48 81 c6")+word(size)
    for pos,length in ranges:
        pre += hx("4c 89 c7 48 81 c7")+word(pos)+hx("b9")+word(length)+hx("f3 a4")
    pre += hx("5f be")+word(size)+hx("b9")+word(OUTPUT)+hx("41 b9")+word(STATE)
    # Save the two destination addresses and keep the nested call aligned.
    pre += hx("52 41 50 48 83 ec 08 e8")
    # Return the entire ordinary output, the requested slice, then u32 status.
    end = hx("48 83 c4 08 5e 5f 48 81 c6")+word(offset)+hx("48 81 c7")+word(OUTPUT)
    end += hx("b9")+word(width)+hx("f3 a4 ab b8")+word(OUTPUT+width+4)+hx("c3")
    return pre+word(len(end))+end


class Observe:
    def __init__(self, adapter, compiler):
        self.entry = adapter.e.entry
        raw = Path(__file__).with_name("windows.hepta.inc").read_bytes()
        image = self.entry.build(compiler,raw)
        need(digest(image) == BUILDER and self.entry.build(compiler,raw) == image,"HIA observer")
        self.tool = self.entry.private(self.entry.SCRATCH/"windows",image)

    def window(self, t, label, raw, work, budget=3000000):
        need(t.idx == 595 and t.row["source"] == SOURCE and t.image == digest(t.body) == IMAGE,
             "unreviewed program")
        frame,ranges = split(raw,work)
        status,(_,out,state),steps = t.reference("f0",[raw,bytes(OUTPUT),work],budget)
        out,state = bytes(out),bytes(state)
        need(len(out) == OUTPUT and len(state) == STATE,"capacity")
        parts = []
        number = pack("<I",status)
        for j,(pos,width) in enumerate(WINDOWS):
            desc = describe(len(raw),j,ranges)
            code = self.entry.build(self.tool,desc)
            need(code == reference(len(raw),j,ranges),"observer mismatch")
            expected = out + state[pos:pos+width] + number
            need(len(expected) <= MAX, "readback")
            receipt = t.compare(code,frame,expected,label+"-"+str(j),"f0",steps,budget,False)
            leaf = self.entry.SCRATCH/("case-595-"+str(len(t.checks)-1))
            leaf.unlink()
            need(t.checks.pop() is receipt,"stale")
            parts.append(dict(offset=pos,size=width,descriptor=digest(desc),code=digest(code),
                              adapter=receipt["adapter"],readback=receipt["readback"],
                              compared=receipt["bytes_compared"]))
        c = dict(case=label,symbol="f0",denied=False,initial=digest(frame),
                 readback=digest(out+state+number),bytes_sent=len(frame)*2,steps=steps,budget=budget,
                 bytes_compared=sum(p["compared"] for p in parts),capacity=[OUTPUT,STATE],
                 result=status,output=digest(out),state=digest(state),prior_state=digest(work),
                 window_builder=BUILDER,parts=parts,ranges=ranges)
        t.checks.append(c)
        return status,out,state,c
