# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read approved object bytes without loading them. No path comes from the request."""
import json
from pathlib import Path
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import TARGETS, checked, digest, need


def catalog():
    raw = checked(HERE/"cases.jsonl", "06e6243f04d90c57a214a480450266ca708f79fd634cb483d79b5baf206d5130")
    return {r["path"]: r for r in map(json.loads, raw.splitlines())}


def u32(data, pos):
    return unpack_from("<I", data, pos)[0]


def u64(data, pos):
    return unpack_from("<Q", data, pos)[0]


def cstr(data, at):
    return data[at:data.index(b"\0", at)].decode("ascii")


def describe(target, row, data):
    index = TARGETS.index(target)
    need(len(data) == row["sizes"][index] and digest(data) == row["objects"][index], "object identity")
    labels = []
    if index < 2:
        need(data[:4] == b"\x7fELF" and u32(data, 16) == 0xb70001, "AArch64 ELF")
        table = u64(data, 40)
        start, size = unpack_from("<QQ", data, table+88)
        symbols, amount = unpack_from("<QQ", data, table+152)
        strings = u64(data, table+216)
        for pos in range(symbols+24, symbols+amount, 24):
            name, binding, _, section, offset, _ = unpack_from("<IBBHQQ", data, pos)
            need(section == 1 and binding in (2, 18), "ELF symbol")
            labels.append((cstr(data, strings+name), binding == 18, offset))
        kind = "ELF64"
    elif index < 4:
        need(u64(data, 0) == 0x0100000cfeedfacf and u32(data, 12) == 1, "Mach-O ARM64")
        need(u64(data, 192) == (1 | 13 << 48 if index == 2 else 2 | 16 << 48), "Apple platform")
        size, start = unpack_from("<QI", data, 144)
        table, count, strings = unpack_from("<III", data, 216)
        for pos in range(table, table+count*16, 16):
            name, binding, section, _, offset = unpack_from("<IBBHQ", data, pos)
            need(section == 1 and binding in (14, 15) and data[strings+name] == 95, "Mach-O symbol")
            labels.append((cstr(data, strings+name+1), binding == 15, offset))
        kind = "Mach-O"
    else:
        need(u32(data, 0) == 0x3aa64 and data[20:26] == b".text\0", "Windows ARM64 COFF")
        size, start = unpack_from("<II", data, 36)
        table, count = unpack_from("<II", data, 8)
        strings = table+18*count
        for pos in range(table+36, strings, 18):
            inline, offset, section, typ, binding, aux = unpack_from("<8sIhHBB", data, pos)
            need((section, typ, aux) == (1, 32, 0) and binding in (2, 3), "COFF function")
            name = (inline.rstrip(b"\0").decode("ascii") if inline[:4] != bytes(4) else
                    cstr(data, strings+u32(inline, 4)))
            labels.append((name, binding == 2, offset))
        kind = "COFF"
    need(len(labels) > 0 and start+size <= len(data) and size % 4 == 0, "text")
    need(len({n for n, _, _ in labels}) == len(labels) and
         all(v < size and v % 4 == 0 for _, _, v in labels), "function offsets")
    return dict(schema="hepta.hia.arm64.object.v1", target=target, format=kind, case=row["path"],
                source_sha256=row["source"], object_sha256=digest(data), object_bytes=len(data),
                text_sha256=digest(data[start:start+size]), text_bytes=size, text_offset=start,
                functions=len(labels), exports=sorted(n for n, public, _ in labels if public),
                executed=False)


def main(args):
    if len(args) != 2 or args[0] not in TARGETS:
        raise ValueError("expected target and corpus key")
    row = catalog().get(args[1])
    if row is None:
        raise ValueError("unknown corpus key")
    return describe(args[0], row, sys.stdin.buffer.read(1048577))


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]), sort_keys=True))
    except ValueError as err:
        print(json.dumps(dict(error=str(err), executed=False)), file=sys.stderr)
        raise SystemExit(2)
