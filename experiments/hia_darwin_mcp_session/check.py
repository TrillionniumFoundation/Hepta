# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the layout and all actual ABI calls without executing generated application code."""
from pathlib import Path
from struct import pack_into,unpack_from
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def need(ok,why):
    if not ok:
        raise ValueError(why)


def model(machine,adapter,entry,codes):
    # Original cross dispatcher and its 16 ABI slots remain at the front of the module group.
    at = 16384+4*len(entry)
    first = at+len(codes[0])-2176
    cursor = at+len(codes[0])
    need(first > at and first % 4 == 0 and len(adapter) == 2176,"ABI table")
    controller = bytearray(codes[0])
    controller[-2176:] = adapter
    for i,code in enumerate(codes[1:17]):
        pc = first+136*i+100
        need(unpack_from("<I",adapter,136*i+100)[0] == 0x94000000,"ABI placeholder")
        pack_into("<I",controller,pc-at,0x94000000 | ((cursor-pc)//4))
        cursor += len(code)
    # Pack contiguous modules 4..16 together for the prior 11-way layout library.
    # The bridge has symbolic BL only to the controller, frontend, compiler, writer and four helpers.
    refs = [str({0:0,2:2,17:5,18:6,19:7,20:8,21:9,22:10}[int(a)]) if isinstance(a,str) else a for a in entry]
    images = [controller]+codes[1:4]+[b"".join(codes[4:17])]+codes[17:]
    return machine.image(refs,images)


def reference(kit,older,core,previous,six):
    sys.path[:0] = [str(kit),str(six),str(previous),str(core)]
    from build import FIRST,IMAGE,digest,frame,seed_build
    import entry
    entry.HERE = HERE
    import layout
    import check_entries
    stream = frame(kit)
    image,codes = seed_build(kit,stream,FIRST)
    need(digest(image) == IMAGE,"fixed compiler")
    machine = layout.layout(older,0x680000,30<<20)
    bridge = json.loads((HERE/"entry.json").read_bytes())
    need(len(bridge) == 316,"entry")
    obj = entry.assembly(list(map(len,codes)))
    need(obj[:len(bridge)*4] == image[16384:FIRST],"entry calls")
    adapter = check_entries.assembled(check_entries.CROSS)
    need(digest(adapter) == "27ce1fa973c8449ca6a05b437e6e92cc51ac906e0660fa374216904319a18118",
         "ABI reference")
    need(model(machine,adapter,bridge,codes) == image,"complete Mach-O")
    return image,codes,machine,adapter,bridge


def calls(kit,older,core,previous,six):
    image,codes,machine,adapter,bridge = reference(kit,older,core,previous,six)
    from build import FIRST,IMAGE,digest
    positions = [FIRST+sum(map(len,codes[:i])) for i in range(len(codes))]
    rows = []
    for pc in range(16384,FIRST,4):
        word, = unpack_from("<I",image,pc)
        if word>>26 == 37:
            target = pc+4*(word&0x3ffffff)
            rows.append([pc,hex(word),target])
    slots = []
    for i in range(16):
        pc = positions[1]-2176+136*i+100
        word, = unpack_from("<I",image,pc)
        need(word>>26 == 37 and pc+4*(word&0x3ffffff) == positions[i+1],"adapter target")
        slots.append([pc,hex(word),positions[i+1]])
    return dict(unsigned=IMAGE,bytes=len(image),entry_calls=rows,dispatch_calls=slots,
                lengths=list(map(len,codes)),adapter=digest(adapter),
                module_code=[digest(c) for c in codes],work=machine.WORK,host_instructions=(FIRST-16384+
                sum(map(len,codes)))//4)


if __name__ == "__main__":
    print(json.dumps(calls(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),indent=2,sort_keys=True))
