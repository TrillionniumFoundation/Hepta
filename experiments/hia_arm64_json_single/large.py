# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author one build-only assembler. The final command keeps the usual 1 MiB input."""
import inspect
from struct import pack_into
from types import SimpleNamespace


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def source(root, extend, cli):
    rows = cli.program()
    # Input extends to 3 MiB. Each mutable buffer extends to 4 MiB.
    for i, rd, old, new in (
            (136,13,16,48), (160,21,16,48),
            (197,25,16,64), (199,26,16,64),
            (215,0,112,144), (217,1,16,48), (225,21,112,144),
            (229,0,129,193), (231,1,16,64), (239,22,129,193),
            (243,0,146,258), (245,1,16,64), (253,23,146,258),
            (382,0,112,144), (391,1,128,192),
            (399,0,129,193), (408,1,145,257),
            (416,0,146,258), (425,1,162,322)):
        need(rows[i] == ("movk",rd,1,old), i)
        rows[i] = ("movk",rd,1,new)
    for i in (258,439):
        need(rows[i] == ("movz",2,0,165), i)
        rows[i] = ("movz",2,0,0)

    def program(sparse=False):
        need(not sparse, "sparse")
        return rows

    cold = SimpleNamespace(**vars(cli.cold))
    cold.START = cold.START.replace("0x540000", "0xf40000")
    derived = SimpleNamespace(**vars(cli))
    derived.source = cli.bind(cli.source, program=program, cold=cold)
    return cli.bind(extend.source, setup=lambda r: (extend.setup(r)[0],derived))(root)


def revised(fn, edits, **globals_):
    code = inspect.getsource(fn)
    for old, new in edits:
        need(code.count(old) == 1, old)
        code = code.replace(old,new)
    env = dict(fn.__globals__, **globals_)
    exec(code,env)
    return env[fn.__name__]


def launcher(cli, capacity, base):
    """Derive guarded startup bytes from symbolic addresses and region extents."""
    spec = cli.observer
    size = 4 << 20
    inp = spec.ORIG + capacity
    output = inp + capacity + 65536
    work = output + size + 65536
    observer = revised(spec.program, [
        ("imm(1, MAX+64)", "imm(1, (MAX if dest == 21 else size)+64)"),
        ("imm(1, base+MAX+64)", "imm(1, base+(MAX if start == 21 else size)+64)"),
        ("    imm(2, 0xa5)\n    call(\"fill\")", "    imm(2, 0)\n    call(\"fill\")"),
        ("    imm(2, 0xa5)\n    call(\"same\")", "    imm(2, 0)\n    call(\"same\")"),
    ], size=size, MAX=capacity, INPUT=inp, OUTPUT=output, WORK=work, BASE=base)
    program = revised(cli.program, [
        ("imm(25,MAX)", "imm(25,size)"), ("imm(26,MAX)", "imm(26,size)"),
    ], observer=SimpleNamespace(program=observer), size=size, MAX=capacity)
    start = SimpleNamespace(program=program, START=spec.START, TEXT=spec.TEXT)
    return cli.bind(cli.layout.entry, observer=start)()


def image(cli, body, final=False):
    base = 0x200000 if final else 0x400000
    capacity = (1 if final else 3) << 20
    rw = 0xd60000 if final else 0xf40000
    caller = launcher(cli, capacity, base)
    end = 8192 + len(body)
    total = (end+65535) & ~65535
    need(end > 8192 and base+total <= 0x500000 and len(caller)+240 <= 8192, "layout")
    out = bytearray(total)
    pack_into("<16sHHIQQQIHHHHHH",out,0,b"\x7fELF\x02\x01\x01",2,183,1,base+240,64,0,0,64,56,3,0,0,0)
    pack_into("<II6Q",out,64,1,5,0,base,base,end,end,65536)
    pack_into("<II6Q",out,120,1,6,total,0x500000,0x500000,0,rw,65536)
    pack_into("<II6Q",out,176,0x6474e551,6,0,0,0,0,0,16)
    out[240:240+len(caller)] = caller
    out[8192:end] = body
    return bytes(out)
