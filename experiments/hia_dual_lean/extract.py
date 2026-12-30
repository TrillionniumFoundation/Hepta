# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Extract checked entry instructions, operands and call targets for both products."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import struct
import sys

HERE = Path(__file__).resolve().parent
CHECK = "c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e"
DUAL = ("dual", "3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f",
        "c584168858a5bdef6c5254d224a02433cdeac71e964a33cd0a2303b9dd7ffd0a",
        "entry prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat "
        "render.flat render-flat.flat enum lower pack linker fp64 wide legacy prior cross",
        "prefix records tasks admit version admit render render_flat fp64 frontend wide frontend "
        "gate admit render normalize emit normalize emit pack prior cpack legacy link")
CROSS = ("cross", "0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60",
         "80628b904d53313f9b3567956f9149d56e8fac907d3232557caa734036bf7e06",
         "entry route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide "
         "rollback wbuf wmut wback",
         "route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide "
         "rollback wbuf wmut wback")


def need(value, detail):
    if not value:
        raise ValueError(detail)


def pinned(file, key):
    data = file.read_bytes()
    need(sha256(data).hexdigest() == key, file)
    return data


def parse(table, length):
    entries = []
    cursor = 256
    for line in table.decode("ascii").splitlines():
        address, raw, key, *rest = line.split("#", 1)[0].split()
        code = bytes.fromhex(raw)
        need(int(address, 16) == cursor and 0 < len(code) <= 15, address)
        width = 0
        target = None
        if key in ("branch", "call"):
            target = int(rest[0], 16)
            need(code[:-4] == (b"\xe8" if key == "call" else b"\xe9") or
                 (key == "branch" and len(code) == 6 and code[0] == 15
                  and 0x80 <= code[1] <= 0x8f), address)
        elif key != "exact":
            width = int(rest[0])
            need(re.fullmatch("[a-zA-Z][a-zA-Z0-9]+", key)
                 and width in (1, 4, 8) and width < len(code), key)
        entries.append((cursor, cursor+len(code), key, width, target, code))
        cursor += len(code)
    need(cursor == length+256, "entry size")
    return entries


def scan(code, entries, fixups):
    fields = {}
    calls = []
    boundaries = {row[0] for row in entries}
    for start, end, key, width, target, expected in entries:
        actual = code[start-256:end-256]
        need(actual[:len(actual)-width] == expected[:len(expected)-width], start)
        if key in ("branch", "call"):
            delta, = struct.unpack("<i", actual[-4:])
            need(target == end + delta, start)
            if key == "branch":
                need(target in boundaries, start)
            else:
                need(fixups.get(end-4) == target and delta >= 0, start)
                calls.append((end, delta, target))
        elif width:
            need(key not in fields, key)
            fields[key] = int.from_bytes(actual[-width:], "little")
    need(len(calls) == len(fixups), "relocations")
    return fields, calls


def check(layout, build, spec):
    key, identity, table, names, roles = spec
    image = pinned(build/("hia-"+key), identity)
    objects = [(build/"objects"/(name+".o")).read_bytes() for name in names.split()]
    need(layout["verify"](objects, image) == len(roles.split()), "complete image")
    definitions = {}
    cursor = 256
    for i, raw in enumerate(objects):
        body, syms, calls = layout["parts"](raw)
        need(len(syms) == 1 and list(syms.values()) == [0], i)
        if i == 0:
            relocations = calls
            length = len(body)
        else:
            need(not calls, "unexpected nested relocations")
        definitions[next(iter(syms))] = cursor
        cursor = (cursor+len(body)+15) & -16
    need([n for offset,n in relocations] == ["hia_"+r for r in roles.split()], "call order")
    targets = {256+offset:definitions[n] for offset,n in relocations}
    entries = parse(pinned(HERE/(key+".map"),table), length)
    entry = image[256:256+length]
    values, calls = scan(entry,entries,targets)
    changed = 0
    for start, end, role, width, _, _ in entries:
        for pos in range(start,end):
            altered = bytearray(entry)
            altered[pos-256] ^= 1
            try:
                fields, _ = scan(altered,entries,targets)
            except ValueError:
                need(pos < end-width, (pos, role))
            else:
                need(pos >= end-width and fields[role] != values[role], pos)
                changed += 1
    branches = sum(row[2]=="branch" for row in entries)
    print(f"{key}: {len(entries)} instructions, {len(values)} fields, {branches} branches, "
          f"{len(calls)} calls, {length} byte controls ({changed} changed field values, "
          f"{length-changed} rejected)", file=sys.stderr)
    return values, calls, len(image)


def main(root, dual, cross):
    script = root/"experiments/hia_x64_allocator/check_link.py"
    pinned(script,CHECK)
    layout = runpy.run_path(str(script))
    print("namespace HiaDual")
    for spec, work, size, items in ((DUAL,dual,"fileBytes","calls"),
                                     (CROSS,cross,"cFileBytes","cCalls")):
        fields, calls, length = check(layout,work,spec)
        for k,v in fields.items():
            print(f"abbrev {k} : Nat := {v}")
        print(f"abbrev {size} : Nat := {length}")
        print(f"def {items} : List (Nat × Nat × Nat) := [")
        print(",\n".join(f"  ({n}, {delta}, {target})" for n,delta,target in calls) + "]")
    print("end HiaDual")


if __name__ == "__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
