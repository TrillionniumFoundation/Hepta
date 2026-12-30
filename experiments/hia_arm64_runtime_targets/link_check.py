# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Freestanding cross-links with LLD. No operating system SDK or deployment."""
from collections import Counter
from pathlib import Path
import re
from struct import unpack_from
import subprocess
from tempfile import TemporaryDirectory
from model_win import need, u32, u64, digest, inspect_pe
from model_runtime import WIN_ARENA


def string(buf, pos):
    return buf[pos:buf.index(b"\0", pos)].decode("ascii")


def visible(names, base, stem=""):
    return {stem+n: base+v for n, b, v in names if b}


def inspect_elf(raw, text, names):
    need(raw[:6] == b"\x7fELF\x02\x01" and u32(raw, 16) == 0xb70003, "AArch64 ET_DYN")
    ph = u64(raw, 32)
    for i in range(unpack_from("<H", raw, 56)[0]):
        off = ph+i*56
        if u32(raw, off) == 1:
            need(u64(raw, off+48) == 16384, "16 KiB segment alignment")
    table = u64(raw, 40)
    count, labels = unpack_from("<HH", raw, 60)
    rows = [unpack_from("<IIQQQQIIQQ", raw, table+i*64) for i in range(count)]
    by_name = {string(raw, rows[labels][4]+r[0]): r for r in rows}
    text_row = by_name[".text"]
    pos, span = text_row[4:6]
    need(span == len(text) and raw[pos:pos+span] == text, "ELF payload")
    pos, span = by_name[".dynsym"][4:6]
    strings = by_name[".dynstr"][4]
    names_out = {}
    for i in range(pos+24, pos+span, 24):
        label, info, _, section, addr, _ = unpack_from("<IBBHQQ", raw, i)
        need(info == 18 and section == rows.index(text_row), "ELF dynamic definition")
        names_out[string(raw, strings+label)] = addr
    need(names_out == visible(names, text_row[3]), "ELF exported addresses")


def inspect_mach(raw, text, names, platform):
    need(u64(raw, 0) == 0x0100000cfeedfacf and u32(raw, 12) == 6, "ARM64 MH_DYLIB")
    start = 32
    symbols = None
    body = None
    version = None
    for _ in range(u32(raw, 16)):
        tag, size = unpack_from("<II", raw, start)
        if tag == 0x19:
            for k in range(u32(raw, start+64)):
                off = start+72+80*k
                if string(raw, off) == "__text":
                    body = unpack_from("<QQI", raw, off+32)
        if tag == 2:
            symbols = unpack_from("<III", raw, start+8)
        if tag == 0x32:
            version = unpack_from("<II", raw, start+8)
        start += size
    need(version == (platform, (13 if platform == 1 else 16) << 16), "device platform and minimum")
    base, count, pos = body
    need(count == len(text) and raw[pos:pos+count] == text, "Mach payload")
    at, n, strings = symbols
    exported = {}
    for i in range(n):
        name, binding, section, _, addr = unpack_from("<IBBHQ", raw, at+i*16)
        if binding & 1:
            need(binding == 15 and section == 1, "Mach public definition")
            exported[string(raw, strings+name)] = addr
    need(exported == visible(names, base, "_"), "Mach exported addresses")


def inspect_win(run, spans, text):
    listing = run(["llvm-objdump-21", "-d", "--no-show-raw-insn", "case.obj"])
    need(not re.search(rb"\b[wx](?:1[89]|2[0-8])\b|<unknown>|\t(?:svc|br|blr|udf|hvc|smc|\.\w+)\b",
                       listing), "unrecognized, reserved, nonvolatile or nonlocal instruction")
    lines = re.findall(rb"(?m)^\s*([0-9a-f]+):\s+([a-z0-9.]+)\b", listing)
    need(len(lines)*4 == len(text), "instruction count")
    need(int(lines[-1][0], 16)+4 == len(text), "final instruction")
    starts = {p for p, _, _, _ in spans}
    count = Counter()
    k = 0
    for position, op in lines:
        if op not in (b"bl", b"b", b"cbz", b"cbnz") and not op.startswith(b"b."):
            need(op not in (b"tbz", b"tbnz", b"adr", b"adrp"), "relative instruction")
            continue
        pos = int(position, 16)
        while pos >= spans[k][1]:
            k += 1
        begin, end, pages, _ = spans[k]
        bits, shift = (26, 0) if op in (b"b", b"bl") else (19, 5)
        half = 1 << (bits-1)
        delta = (u32(text, pos) >> shift) % (half*2)
        addr = pos+4*((delta ^ half)-half)
        if op == b"bl":
            need(addr in starts, "call destination")
            count["calls"] += 1
        else:
            need(begin+8*(pages+1) <= addr < end, "intra-function branch")
            count["branches"] += 1
    for p, _, pages, _ in spans:
        if not pages:
            need(text.startswith(WIN_ARENA, p), "dynamic stack after FP-only prologue")
    unwind = run(["llvm-readobj-21", "--unwind", "case.obj"])
    need(unwind.count(b"RuntimeFunction {") == len(spans), "unwind frame count")
    need([int(v) for v in re.findall(rb"FunctionLength: (\d+)", unwind)] ==
         [end-start for start, end, _, _ in spans], "function spans")
    offsets = [s//4 for _, _, _, scopes in spans for s in scopes]
    need([int(v) for v in re.findall(rb"StartOffset: (\d+)", unwind)] == offsets, "epilogues")
    need([int(v) for v in re.findall(rb"EpilogueStartIndex: (\d+)", unwind)] ==
         [3*p for _, _, p, scopes in spans for _ in scopes], "epilogue indices")
    count.update(instructions=len(lines), epilogues=len(offsets))
    return count


def link(objects, sections, spans, tmp):
    hashes = []
    with TemporaryDirectory(dir=tmp) as work:
        def run(args):
            return subprocess.check_output(args, cwd=work, input=b"", timeout=60)

        for i, (raw, (body, names)) in enumerate(zip(objects, sections, strict=True)):
            name = "case.obj" if i == 4 else "case.o"
            (Path(work)/name).write_bytes(raw)
            if i <= 1:
                run(["ld.lld-21", "-m", "aarch64elf", "-shared", "--no-undefined", "-z",
                     "max-page-size=16384", "-soname", "case.so", "-o", "case.so", name])
                data = (Path(work)/"case.so").read_bytes()
                inspect_elf(data, body, names)
            elif i <= 3:
                target, version = ("macos", "13.0") if i == 2 else ("ios", "16.0")
                run(["ld64.lld-21", "-arch", "arm64", "-platform_version", target, version,
                     version, "-dylib", "-o", "case.dylib", "-install_name", "case.dylib", name])
                data = (Path(work)/"case.dylib").read_bytes()
                inspect_mach(data, body, names, i-1)
            else:
                pe = ["ld.lld-21", "-flavor", "link", "/machine:arm64", "/dll", "/noentry",
                      "/nodefaultlib", "/opt:noref,noicf", "/timestamp:0", "/out:case.dll"]
                run(pe+["/export:"+n for n in sorted(visible(names, 0))]+[name])
                data = (Path(work)/"case.dll").read_bytes()
                need(inspect_pe(data, raw, names) == body, "Windows linked payload")
                facts = inspect_win(run, spans, body)
            hashes.append(digest(data))
    return hashes, facts
