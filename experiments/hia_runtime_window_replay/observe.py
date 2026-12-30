# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Windowed observation for one pinned, deterministic, in-memory fixture."""
from hashlib import sha256
from pathlib import Path
from struct import pack
import sys

WINDOWS = ((0, 5242880), (5242880, 4257120))
STATE = 9500000
OUTPUT = 74016
MAX = 8 << 20
BUILDER = "acd54e2fdb85b107b3f5ca3f6362babcc4323f059d01d9882053beae12749ab4"
SOURCE = "e3a835a23cb7b8d61ce1a24719a2289bcad3a3487f2dd4c09d7c9d1f68becde5"
IMAGE = "ecec36d376331a8977fea42f29431f14610f5ca3667a08bc8851d2befc553b6e"
PIN = {"samples.py":"0825aa6ada29bac06e7e72a4ecb08847f30b464b73fbd927c33e881ba362f458",
       "vm_chain.py":"55273398a9926a6e83156f995a99388fc19e1a41433be01c11fd4d8a53e85954",
       "compare.py":"5881044e3c08dd161ded02d22a50e881f06371c0a5f40a9153d28c186da7aa10",
       "vm_only.json":"c266f7d4a3c100b5818c1a2ddc8f3857a3e33951d37b29a59824d92db3ed4c36"}


def digest(data):
    return sha256(data).hexdigest()


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def prior(directory):
    for path, stamp in PIN.items():
        need(digest((directory/path).read_bytes()) == stamp, path)
    sys.path.insert(0, str(directory))
    import vm_chain
    return vm_chain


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
        need(t.idx == 640 and t.row["source"] == SOURCE and t.image == digest(t.body) == IMAGE,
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
            leaf = self.entry.SCRATCH/("case-640-"+str(len(t.checks)-1))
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
