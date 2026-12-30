# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Inspect fixed objects and locally linked, unloaded dylibs with Apple tools."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from struct import unpack, unpack_from
from tempfile import TemporaryDirectory

from model import check


TARGETS = {
    "macos": ("arm64-apple-macos13", "macosx", 1, 13),
    "ios": ("arm64-apple-ios16.0", "iphoneos", 2, 16),
}


def image(raw, code, target):
    check(unpack_from("<4I", raw) == (0xfeedfacf, 0x100000c, 0, 6), "arm64 dylib")
    offset = 32
    versions, addresses = [], []
    for _ in range(unpack_from("<I", raw, 16)[0]):
        cmd, length = unpack_from("<II", raw, offset)
        if cmd == 25 and raw[offset+8:offset+15] == b"__TEXT\0":
            check(raw[offset+72:offset+79] == b"__text\0", "Apple __text")
            addr, size, start = unpack_from("<QQI", raw, offset+104)
            check(size == len(code) and raw[start:start+size] == code, "linked bytes")
            addresses.append(addr)
        elif cmd == 50:
            versions.append(unpack_from("<II", raw, offset+8))
        offset += length
    check(len(addresses) == 1 and versions == [(target[2], target[3] << 16)], "SDK target")
    return addresses[0]


def names(mac, nm, path, symbols, addr):
    lines = mac.call([nm, "-p", path]).decode().splitlines()
    actual = sorted((int(a, 16), k, s) for a, k, s in (line.split() for line in lines if line))
    expect = sorted((addr + off, "T" if external else "t", "_" + name) for name, external, off in symbols)
    check(actual == expect, ("defined symbols only", path.name))


def branch(offset, word):
    value = word & 0x3ffffff
    return offset + 4*(value - ((value >> 25) << 26))


def inspect(assembly, body, doc, row):
    instructions, labels, symbols = row
    words = unpack(f"<{len(instructions)}I", body)
    result = Counter(instructions=len(words), functions=len(symbols), objects=1)
    internal = {4*i for name, i in labels.items() if name.startswith(".Lf")}
    starts = internal | {offset for _, _, offset in symbols}
    result["frames"] = len(starts)
    result["wrappers"] = len(starts) - len(symbols)
    check(words.count(0x910003fd) == len(starts), "frame count")
    for i in starts:
        pos = i//4
        while words[pos] == 0xd14007ff:  # sub sp, sp, #4096
            check(words[pos+1] == 0xa9007bfd, "frame record")
            pos += 2
        check(pos > i//4 and words[pos] == 0x910003fd, "x29 setup")
    for j, f in enumerate(doc["functions"]):
        fn, public, _ = symbols[j]
        check(fn == f["name"] and public == (fn in doc.get("exports", [])), "export")
        kinds = [p["type"] for p in f["params"]]
        borrowed = any(k in {"readbuf", "mutbuf"} for k in kinds)
        if public:
            check(not ({"buffer", "chain", "readbuf", "mutbuf"} & set(kinds)) and
                  len(kinds)+sum(k in {"readbuf", "mutbuf"} for k in kinds) <= 8 and
                  len(f["returns"]) == 1 and
                  f["returns"][0] in {"i32", "i64", "u32", "u64", "usize", "u8", "bool"}, "C ABI")
            result["exports"] += 1
            result["public_borrowed"] += borrowed
        result["borrowed"] += borrowed
        result["alloc_effect"] += "alloc" in f["effects"]
        pos = labels[f".Lf{j}"]
        while words[pos] == 0xd14007ff:
            pos += 2
        pos += 1
        reg = 0
        for k in kinds:
            if k in {"u8", "bool", "u32", "i32"}:
                normal = (0x93407c00 if k == "i32" else
                          0xd3400000 | ({"bool": 0, "u8": 7, "u32": 31}[k] << 10))
                check(words[pos] == normal | (reg << 5) | reg, "formal extension")
                result["normalize_"+k] += 1
                pos += 1
            for _ in range(2 if k in {"buffer", "readbuf", "mutbuf"} else 1):
                check(words[pos] & 0xffc003ff == 0xf90003e0 | reg, "formal store")
                pos += 1
                reg += 1
        if f["entry"] != f["blocks"][0]["id"]:
            index = [b["id"] for b in f["blocks"]].index(f["entry"])
            check(words[pos] >> 26 == 5 and branch(pos*4, words[pos]) == 4*labels[f".Lb{j}_{index}"],
                  "late entry")
            result["late_entry"] += 1
    decoded = re.findall(r"^([0-9a-f]{16})[ \t]+(\S+)([^\n]*)$", assembly, re.M)
    check(len(decoded) == len(words), "complete disassembly")
    for i, (offset, mnemonic, args) in enumerate(decoded):
        check(int(offset, 16) == i*4 and not mnemonic.startswith("."), "decoded address")
        check(not re.search(r"\b[xw](?:1[89]|2[0-8])\b", args), "x18 or callee-saved GPR")
        check(mnemonic not in {"br", "blr", "svc", "hvc", "smc", "udf"}, "indirect call or syscall")
        if mnemonic == "bl":
            check(words[i] >> 26 == 37 and branch(i*4, words[i]) in internal, "internal call")
            result["direct_calls"] += 1
        if mnemonic == "brk":
            n = (words[i] >> 5) & 65535
            check(words[i] & 0xffe0001f == 0xd4200000 and n in range(1, 6), "BRK reason")
            result[f"brk{n}"] += 1
        if mnemonic == "ret":
            check(i >= 2 and words[i-2] == 0xa9407bfd and words[i] == 0xd65f03c0 and
                  words[i-1] in {0x914003ff | (p << 10) for p in range(1, 7)}, "epilogue")
            result["returns"] += 1
    return result


def examine(mac, folder, tasks):
    clang, nm, otool = (mac.call(["xcrun", "--find", name]).decode().strip()
                        for name in ("clang", "llvm-nm", "otool"))
    roots = {key: mac.call(["xcrun", "--sdk", target[1], "--show-sdk-path"]).decode().strip()
             for key, target in TARGETS.items()}

    def single(job):
        key, path, body, doc, row = job
        target = TARGETS[key]
        names(mac, nm, path, row[2], 0)
        report = inspect(mac.call([otool, "-tvV", path]).decode(), body, doc, row)
        with TemporaryDirectory(dir=folder) as work:
            out = Path(work)/"check.dylib"
            mac.call([clang, "-target", target[0], "-isysroot", roots[key], "-dynamiclib", path, "-o", out])
            names(mac, nm, out, row[2], image(out.read_bytes(), body, target))
        return key, report

    totals = {key: Counter() for key in TARGETS}
    with ThreadPoolExecutor(max_workers=4) as runner:
        for key, report in runner.map(single, tasks):
            totals[key].update(report)
    check(totals["macos"] == totals["ios"], "equal instruction checks")
    return totals["macos"]
