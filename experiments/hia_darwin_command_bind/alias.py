# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Add a single explicit f0 alias to a pinned source/object pair. Never run the result."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack_from, pack_into
import subprocess
import sys

PINS = {
    "hia-coff": "df05ecde368cf3489099a1402cb1d3a5d4af4868ce1b97faef1fd9ceb9ae06ad",
    "hia-commands": "9e96f05ab9d77a396d7b0d587dc06c55d956bd05dfd269ad64e18d4b427fa00b",
    "hia-frontend": "a1bd68d050ecb5b4ffd0116f900866c07d88716e44eff2ec1366088051d4138e",
    "hia-bind": "fedb94468128bfdfdec0afa3c747700f4c3d7e1f4e356525412d35d0fde7ad60",
    "hia-check": "68162205221ec99d37c30339019de5803b8b6fb261276e3d5639d2335850f321"
}
TARGETS = (b"aarch64-unknown-linux-gnu", b"aarch64-linux-android", b"arm64-apple-macos13",
           b"arm64-apple-ios16.0", b"aarch64-pc-windows-msvc")
EXPECTED = "7cd412d6c589df415a059e95ff85dca2f4505f17c92e5c0e070229cb489eca0b"
FIXTURE = ("e2496e5b8704e2de18674c537dd0e1d9a8b599c273316da9b205e4153626db8a",
           "f5a97843ac639e9ac7f94bf8c41ea44c90faa438b9feb70b3dcca7a3a42e0ef2",
           "df09fd03c5b6a9201d1ba2a7e44e578adc82e9486d1531f666b6b56696ce91e0",
           "9d499bc07166565d30d22fc4f3282f810bc90b0ba54e1d90c6659cd133a2c729")


def digest(data):
    return sha256(data).hexdigest()


def need(test, why):
    if not test:
        raise ValueError(why)


def pinned(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path)
    return data


def tool(kit, name):
    exe = kit/name
    pinned(exe, PINS[name])
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", exe], check=True, timeout=30)
    return exe


def invoke(exe, data, status=0):
    result = subprocess.run([exe], input=data, capture_output=True, timeout=65)
    need(result.returncode == status and not result.stderr and bool(result.stdout) == (status == 0),
         (exe.name, digest(data), result.returncode))
    return result.stdout


def original(compiler, src, target):
    raw = target+b"\n"+src
    need(len(raw) <= 1 << 20, "request limit")
    return invoke(compiler, raw)


def derived_apple(obj, target, alias):
    # Reconstruct from the checked local-only object. Every existing nlist keeps
    # its string index, binding, section and address. An extra nlist is appended.
    need(target in TARGETS[2:4] and re.fullmatch(rb"hia_[a-z0-9_]{1,59}", alias), "target and alias")
    need(unpack_from("<4I", obj) == (0xfeedfacf,0x100000c,0,1), "MH_OBJECT")
    platform = 1 if target == TARGETS[2] else 2
    need(unpack_from("<I", obj, 192)[0] == platform, "platform")
    table, count, strings, size = unpack_from("<4I", obj, 216)
    need(1 <= count <= 192 and table+16*count == strings and strings+size == len(obj), "symbols")
    need(unpack_from("<6I",obj,240) == (0,count,count,0,count,0), "local group")
    cur = 1
    for j in range(count):
        idx, flags, sect, desc, off = unpack_from("<IBBHQ", obj, table+16*j)
        need((idx,flags,sect,desc) == (cur,14,1,0), "local N_SECT")
        end = obj.index(0, strings+idx)
        name = obj[strings+idx:end]
        if j == 0:
            need(name == b"_f0" and off == 0, "first f0")
        need(name != b"_"+alias, "symbol collision")
        cur = end-strings+1
    need(not any(obj[strings+cur:]), "padding")
    result = bytearray(obj[:strings])+bytearray(16)+obj[strings:strings+cur]+b"_"+alias+b"\0"
    result += bytes(-len(result)%8)
    pack_into("<IBBHQ", result, strings, cur, 15, 1, 0, 0)
    pack_into("<III", result, 220, count+1, strings+16, len(result)-strings-16)
    pack_into("<II", result, 252, 1, count+1)
    return bytes(result)


def named(compiler, src, target, alias, obj):
    expected = derived_apple(obj, target, alias)
    data = target+b" f0 8388608 "+alias+b"\n"+src
    need(len(data) <= 1 << 20, "named request limit")
    got = invoke(compiler, data)
    need(expected == got, "whole Mach-O object")
    return got


def index(ref, i):
    start = 1592+i*212
    return (ref[start:start+32].hex(), *(ref[start+32+36*j:start+64+36*j].hex() for j in (0,2,3)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("kit", "binding", "source", "out"):
        parser.add_argument("--"+key, type=Path, required=True)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--select", choices=["f0"], required=True)
    parser.add_argument("--available-stack", type=int, required=True)
    parser.add_argument("--alias", required=True)
    parser.add_argument("--target", choices=[TARGETS[k].decode() for k in (0,2,3)], required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.binding.resolve(strict=True)))
    import binding
    kit = args.kit.resolve(strict=True)
    src = binding.read(args.source)
    alias, target = args.alias.encode("ascii"), args.target.encode("ascii")
    need(args.available_stack == binding.STACK and binding.profile(src), "stack and entry")
    need(re.fullmatch(rb"hia_[a-z0-9_]{1,59}", alias), "alias")
    key = digest(src)
    record = FIXTURE
    if key != FIXTURE[0]:
        need(args.ledger, "trusted ledger required")
        ref = pinned(args.ledger, EXPECTED)
        matches = {index(ref, i) for i in range(1364) if index(ref, i)[0] == key}
        need(len(matches) == 1, "unregistered source")
        record, = matches
    exe = tool(kit, "hia-commands")
    elf = original(exe, src, TARGETS[0])
    need(digest(elf) == record[1], "original ELF")
    packet, want, _ = binding.proposal(src, elf, alias, args.select, args.available_stack)
    result = invoke(tool(kit, "hia-bind"), packet)
    need(result == want, "whole ELF")
    if target != TARGETS[0]:
        obj = original(exe, src, target)
        need(digest(obj) == record[TARGETS.index(target)], "original Mach-O")
        result = named(exe, src, target, alias, obj)
    with args.out.open("xb") as file:
        file.write(result)
    print(digest(result))


if __name__ == "__main__":
    main()
