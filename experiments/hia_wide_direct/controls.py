"""Probe private record ceilings, framed admission and the exact call-stack boundary."""
import json
import os
from pathlib import Path
import runpy
import signal
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/"qualify.py"))
require, digest, cli = (Q[k] for k in ("require", "digest", "cli"))
HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost\n"
ENTRY = b"""fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
"""
END = b'  v3:u32 = const() {"value":7}\n  ret(v3)\nend\n'
BASE = HEADER + ENTRY + END
COUNT = HEADER + ENTRY + b"""  v3:usize = const() {"value":0}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u32 = call(v4) {"function":"f1"}
  ret(v5)
end
fn f1(v0:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":0}
  v2:bool = compare.eq(v0,v1)
  branch v2 b1() b2(v0)
block b1()
  v3:u32 = const() {"value":0}
  ret(v3)
block b2(v4:u64)
  v5:u64 = const() {"value":1}
  v6:u64 = int.sub.wrap(v4,v5)
  v7:u32 = call(v6) {"function":"f1"}
  v8:u32 = const() {"value":1}
  v9:u32 = int.add.wrap(v7,v8)
  ret(v9)
end
"""


def functions(n):
    return BASE + b"".join(("fn f%d() -> (u32) effects(trap) entry(b0)\nblock b0()\n" % i).encode() +
                          b'  v0:u32 = const() {"value":0}\n  ret(v0)\nend\n' for i in range(1,n))


def blocks(n):
    parts = [BASE]
    n -= 1
    while n:
        size = min(256,n)
        parts.append(("fn f%d() -> (u32) effects(trap) entry(b0)\nblock b0()\n" % len(parts) +
                      "".join("  jump b%d()\nblock b%d()\n" % (i,i) for i in range(1,size)) +
                      '  v0:u32 = const() {"value":7}\n  ret(v0)\nend\n').encode())
        n -= size
    return b"".join(parts)


def values(n):
    return HEADER + ENTRY + "".join('  v%d:u32 = const() {"value":0}\n' % i for i in range(3,n)).encode() + (
        "  ret(v%d)\nend\n" % (n-1)).encode()


def instructions(n):
    parts = [BASE]
    n -= 1
    while n:
        size = min(2000,n)
        parts.append(("fn f%d() -> (u32) effects(trap) entry(b0)\nblock b0()\n" % len(parts) +
                      "".join('  v%d:u32 = const() {"value":0}\n' % i for i in range(size)) +
                      "  ret(v%d)\nend\n" % (size-1)).encode())
        n -= size
    return b"".join(parts)


def matrix():
    for builder, n in ((values,4096), (functions,192), (blocks,3072), (instructions,16384)):
        for delta in (-1, 0, 1):
            yield builder.__name__+"-"+str(n+delta), builder(n+delta), 0 if delta <= 0 else 2
    yield "metered-leaf", b"HBR1"+BASE, 0
    yield "no-tag", COUNT, 2
    yield "near-tag", b"HBR2"+COUNT, 2
    yield "double-tag", b"HBR1HBR1"+COUNT, 2
    yield "short-tag", b"HBR", 2
    yield "empty-frame", b"HBR1", 2
    yield "missing-trap-effect", b"HBR1"+BASE.replace(b",trap",b""), 2
    yield "framed-exec", b"HBR1"+BASE.replace(b" selfhost\n",b" selfhost_exec\n"), 2
    yield "framed-export", b"HBR1"+BASE.replace(b"\nfn ",b"\nexports(f1)\nfn ",1)+functions(2)[len(BASE):], 2
    yield "unknown-target", b"HBR1"+COUNT.replace(b'"f1"',b'"f9"',1), 2
    yield "wrong-call-type", b"HBR1"+COUNT.replace(b"call(v4)",b"call(v1)",1), 2
    yield "wrong-return", b"HBR1"+COUNT.replace(b"ret(v5)",b"ret(v4)",1), 2
    yield "missing-branch", b"HBR1"+COUNT.replace(b"b1()",b"b3()",1), 2
    yield "duplicate-block", b"HBR1"+COUNT.replace(b"block b2(",b"block b1("), 2
    yield "unreachable", b"HBR1"+BASE[:-4]+b'block b1()\n  v4:u32 = const() {"value":3}\n  ret(v4)\nend\n', 2
    yield "input-overflow", BASE+b" "*(2**20-len(BASE)+1), 3


def boundary(q, command, work):
    from hepta.hia_agent_assembly import assemble_program
    require(len(assemble_program(COUNT).as_dict()["functions"]) == 2, "counter assembly")
    flat = cli(command,b"HBR1"+COUNT)
    obj = cli(command,b"HBR1"+q.profile_source(COUNT, "selfhost_elf"))
    record = Q["product"](q, work, "depth", flat, obj)
    # f0 has six slots, f1 ten. Account for two private words, the
    # outgoing argument and result areas, and the two 8-byte pushes.
    outer, inner = ((v+1)*16+576+16 for v in (6,10))
    limit = (4*(1<<20)-96-outer)//inner-1
    for cost in (outer,inner):
        pattern = bytes.fromhex("55 48 89 e5 81 ea")+struct.pack("<I",cost)+bytes.fromhex("73 02 0f 0b")
        require(flat.count(pattern) == 1, "unexpected stack charge")
    probes = {}
    for n in (0, 1, limit-1, limit, limit+1, limit+2, 2**64-1):
        for form, ext in (("flat-x86-64", ".raw"), ("linked-selfhost", ".so")):
            with TemporaryDirectory(dir=work) as tmp:
                r, out = q.invoke(tmp, "depth", work/("depth"+ext), struct.pack("<Q", n),
                                  image_format=form, capacity=32, workspace_size=32,
                                  observe_trap_writes=True)
            require(out == b"\xa5"*32, "counter wrote output")
            if n <= limit:
                require(r["status"] == "returned" and r["source_unchanged"] is True
                        and r["result_u64"] == n, ("counter result", n, r))
                status = "returned"
            else:
                require(r["status"] == "child_failed" and r["returncode"] == -signal.SIGILL,
                        ("counter resource trap", n, r))
                status = "SIGILL"
            probes.setdefault(str(n),[]).append(status)
    return dict(outer=outer, inner=inner, last_success=limit, probes=probes, artifacts=record)


def main(root, command, work):
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    require(digest(command.read_bytes()) == Q["IMAGES"]["bounded"], "unqualified command")
    work.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from tools import qualify_hia_selfhost as q
    cases = {}
    for key, source, status in matrix():
        print(key, flush=True)
        output = cli(command, source, status)
        cases[key] = dict(input=digest(source), status=status, size=len(output),
                          output=digest(output) if output else None)
    record = dict(cases=cases, boundary=boundary(q, command, work), compiler=digest(command.read_bytes()),
                  script=digest(Path(__file__).read_bytes()))
    raw = (json.dumps(record, indent=2, sort_keys=True)+"\n").encode()
    (work/"controls.json").write_bytes(raw)
    print("WIDE_DIRECT_CONTROLS_PASS", len(cases), record["boundary"]["last_success"], digest(raw))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
