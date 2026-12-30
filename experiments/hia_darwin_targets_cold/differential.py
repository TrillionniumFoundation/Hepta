# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check all module rebuilds. No variant is ever signed, written to disk or run."""
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bootstrap import load, checked, need, digest, assemble, FIRST, IMAGE, STREAM
from mach import image, TEXT, STUBS
from replay import IMAGE as SIGNED, request

LABELS = ("route", "nominal", "task", "admission", "version", "emit", "frontend",
          "assembler", "writer", "driver", "windows")
CHANGES = [
    ("v5","u64",2,"add"), ("v5","u64",131072,"sub"), ("v5","u64",131072,"sub"),
    ("v43","u64",4294967293,"sub"), ("bound","u8",8,"sub"), ("v5","u64",33554432,"add"),
    ("v5","u64",65536,"add"), ("v5","u64",1048576,"add"), ("v40","u64",1048576,"sub"),
    ("v5","u64",8,"add"), ("v5","u64",400,"add"),
]


def words(data, parts, bridge):
    need(data == image(bridge, parts), "Mach-O layout")
    pc = TEXT
    calls = {}
    for token in bridge:
        word, = unpack_from("<I", data, pc)
        if word >> 26 == 37:
            dest = pc+4*(word & 0x3ffffff)
            need(pc < dest and (dest < STUBS or dest in (STUBS,STUBS+12)),
                 "forward BL")
            if isinstance(token, str):
                need(dest == FIRST+sum(map(len, parts[:int(token)])), "module entry")
            else:
                need(dest < FIRST or dest in (STUBS, STUBS+12), "local label or stub")
            calls[pc] = (word, dest)
        pc += 4
    need(pc == FIRST, "bridge size")
    return calls


def compare(tool, home):
    seed = load(home)
    checked(tool, SIGNED)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", tool], check=True, timeout=30)
    stream = checked(home/"stream", STREAM)
    base, bodies = assemble(seed, stream)
    need(digest(base) == IMAGE and request(tool, stream) == base, "baseline")
    bridge = json.loads(checked(HERE/"entry.json", "2ae1c049056e0b54f02cc4eec8b11fecad3603789588bb73b6845bee969d87c0"))
    initial = words(base, bodies, bridge)
    parts = re.split(rb"(?<=\n)(?=hia-asm\.v1 )", stream)
    need(len(LABELS) == len(CHANGES) == len(parts) == len(bodies), "modules")
    variations = {}
    for i, name in enumerate(LABELS):
        var, typ, value, op = CHANGES[i]
        line = f'  {var}:{typ} = const() {{"value":{value}}}\n'
        expr = (f'  savedword:{typ} = const() {{"value":{value}}}\n'
                f'  changedby:{typ} = const() {{"value":1}}\n'
                f'  {var}:{typ} = int.{op}.wrap(savedword,changedby)\n')
        variant = parts.copy()
        variant[i] = parts[i].replace(line.encode(), expr.encode(), 1)
        need(variant[i] != parts[i], ("mutation", name))
        raw = b"".join(variant)
        want, new = assemble(seed, raw)
        actual = request(tool, raw)
        need(actual == want and actual != base, ("variant", name))
        need(new[:i]+new[i+1:] == bodies[:i]+bodies[i+1:], "sibling bodies")
        growth = len(new[i])-len(bodies[i])
        need(0 < growth < 512 and not growth % 4, "growth")
        moved = []
        sites = words(actual, new, bridge)
        need(sites.keys() == initial.keys(), "call sites")
        for pc, (word, dest) in initial.items():
            token = bridge[(pc-TEXT)//4]
            delta = growth if isinstance(token, str) and int(token) > i else 0
            need(sites[pc] == (word+delta//4, dest+delta), "BL delta")
            if delta:
                moved.append(pc)
        need(bool(moved) == (i != 10), "later modules")
        variations[name] = dict(source=digest(raw), image=digest(actual), growth=growth, moved=moved)
    need(len({row["image"] for row in variations.values()}) == len(parts), "distinct variants")
    rejected = {}
    for label, data in {
        "nine": b"".join(parts[:9]), "short": b"".join(parts[:-1]), "extra": stream+parts[0],
        "no_lf": stream[:-1], "unknown_op": stream.replace(b"buffer.len(", b"buffer.na(", 1),
        "dialect": stream.replace(b"hia-asm.v1", b"hia-asm.v2", 1),
        "large": parts[0].ljust(1048577)+b"\n"+b"".join(parts[1:]),
    }.items():
        request(tool, data, 75)
        rejected[label] = digest(data)
    return dict(unsigned=IMAGE, signed=SIGNED, stream=STREAM, image_bytes=len(base), source_bytes=len(stream),
                signed_bytes=tool.stat().st_size, variants=variations, rejected=rejected, variants_executed=False,
                calls=[(pc, *info) for pc, info in initial.items()],
                modules={key: dict(source=digest(src), text=digest(text), size=len(text))
                         for key, src, text in zip(LABELS, parts, bodies)})


if __name__ == "__main__":
    result = compare(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
    print(json.dumps(result, sort_keys=True, indent=2))
