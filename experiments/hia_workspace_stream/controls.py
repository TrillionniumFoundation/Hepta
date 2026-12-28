"""Exercise frame boundaries without executing synthetic source or records."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

HEADER = b"hia-asm.v1 hepta.hia.program.v9 probe\n"


def graph(bodies):
    n = len(bodies)
    items = bytearray(struct.pack("<3Q", n, n, 4))
    at = len(HEADER)
    for i, body in enumerate(bodies):
        items.extend(struct.pack("<5Q", 0, at, at+len(body), i, 3 if i == 0 else i-1))
        at += len(body)
    return bytes(items)+bytes(n*n)


def item(n):
    return struct.pack("<Q", n) + b"{" + b"x"*(n-2) + b"}"


def body(n):
    return b"fn f0"+b"."*(n-10)+b"\nend\n"


def run(program):
    def pin():
        if sha256(program.read_bytes()).hexdigest() != "fc71884e91dca2b04a6bcf921a5f014cd3176e0c9a5cd84d3d154039f82b6fce":
            raise ValueError("unexpected frame producer")
    pin()
    bodies = (body(275000-len(HEADER)), body(17), body(18), body(19))
    plan = graph(bodies)
    cap = 900000-len(plan)-33-len(b"probe")
    first = item(cap-8)
    remain = item(2)+item(3)+item(4)
    raw = HEADER+b"".join(bodies)
    meta = b"F0000"+HEADER+plan
    literal = b"hia-asm.v1 hepta.hia.program.v9 assembly_core_frontend\n"
    prefix = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
    def frame(i, j, payload, following, module=0):
        return (struct.pack("<QQ", following, len(payload)) + plan +
                struct.pack("<4QB", module, i, j, 5, 9)+b"probe"+payload)
    ok = [
        (b"R"+literal+b"b", prefix+b"b"),
        (b"P"+raw, b"\x04"+raw),
        (b"S000"+plan+raw, struct.pack("<Q", 1)+HEADER+bodies[0]),
        (b"S001"+plan+raw, bytes(8)+HEADER+b"".join(bodies[1:])),
        (meta+first+remain, frame(0, 1, first, 1)),
        (b"F0013"+HEADER+plan+remain, frame(1, 4, remain, 0, 3)),
        (meta+item(3)+remain, frame(0, 4, item(3)+remain, 0)),
    ]
    large = (body(275001-len(HEADER)), *bodies[1:])
    bad = [
        b"", b"S", b"R"+literal, b"R"+HEADER, b"R"+literal[:-1]+b"bb",
        b"P"+HEADER.replace(b"v9", b"v7"), b"P"+HEADER.replace(b"probe", b""),
        b"P"+HEADER.replace(b"probe", b"Big"), b"P"+HEADER.replace(b"probe", b"a"*49),
        b"P"+(HEADER + bytes(700001-len(HEADER))), b"S004"+plan+raw, b"S00x"+plan+raw,
        b"S001"+plan+raw+b"x", b"S000"+plan+raw[:-1], b"Q000"+plan+raw,
        b"S000"+plan+raw.replace(b"fn f", b"fn F", 1),
        b"S000"+plan+raw.replace(b"\nend\n", b"\nEND\n", 1),
        b"S000"+graph(large)+HEADER+b"".join(large),
        meta+item(2)*5, meta+item(2)*3, meta+first[:-1], meta+item(cap-7)+remain,
        meta+struct.pack("<Q", 2**64-1)+remain, meta+struct.pack("<Q", 1)+b"x"+remain,
        meta+struct.pack("<Q", 2)+b"[}"+remain, meta+struct.pack("<Q", 2)+b"{]"+remain,
        meta+item(3)+remain[:-1],
        b"F0004"+HEADER+plan+remain, b"F0040"+HEADER+plan+remain, b"F0000"+HEADER,
    ]
    for at, value in ((0, 257), (0, 0), (8, 3), (8, 5), (16, 2), (32, 0), (40, len(raw)+1),
                      (72, len(HEADER)), (80, 0)):
        altered = bytearray(plan)
        struct.pack_into("<Q", altered, at, value)
        bad.append(b"S000"+bytes(altered)+raw)
    digest = sha256()
    for i, (request, expected) in enumerate(ok + [(case, b"") for case in bad]):
        p = subprocess.run([program], input=request, capture_output=True, timeout=20, env={"PATH": ""})
        if p.returncode != (0 if expected else 2) or p.stdout != expected or p.stderr:
            raise ValueError((i, p.returncode, len(p.stdout), len(expected)))
        digest.update(sha256(request).digest()+bytes([p.returncode])+sha256(p.stdout).digest())
    pin()
    return dict(accepted=len(ok), refused=len(bad), transcript=digest.hexdigest(),
                driver=sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)), sort_keys=True))
