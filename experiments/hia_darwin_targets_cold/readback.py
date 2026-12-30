# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind the Lean call table to signed and unsigned code and the macOS disassembly."""
import json
from pathlib import Path
import re
from struct import iter_unpack, unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bootstrap import IMAGE, FIRST, checked, digest, need
from replay import IMAGE as SIGNED
from mach import TEXT, STUBS, BASE, DATA
from differential import LABELS

SITES = (STUBS, 16600, STUBS+12, "driver", 16832, "driver", "windows", "route", "nominal",
         "task", 17508, "admission", 17508, 17508, "version", "emit", "frontend", 17508,
         "assembler", "writer", "assembler", 17484, 17484, "writer")


def run(*args):
    return subprocess.check_output(list(args), timeout=90)


def branch(pc, word):
    if word & 0x7c000000 == 0x14000000:  # B, BL
        field, bits = word, 26
    elif word & 0xff000010 == 0x54000000 or word & 0x7e000000 == 0x34000000:
        field, bits = word >> 5, 19  # B.cond, CBZ, CBNZ
    elif word & 0x7e000000 == 0x36000000:
        field, bits = word >> 5, 14  # TBZ, TBNZ
    else:
        return None
    sign = 1 << (bits-1)
    delta = ((field & (2*sign-1)) ^ sign)-sign
    return pc+4*delta


def inspect(path):
    unsigned = checked(path/"g0.unsigned", IMAGE)
    exe = path/"g3"
    signed = checked(exe, SIGNED)
    run("/usr/bin/codesign", "--verify", "--strict", exe)
    need(unsigned[TEXT:] == signed[TEXT:len(unsigned)], "text and link payload retained")
    info = json.loads(checked(HERE/"differential.json",
                              "84e905f52c392141430c0db97ac7b215f002da401078efb4a97844185e20a221"))
    lean = checked(HERE/"Darwin.lean", "4d42f086c0b0d24f100dce49c3cdd1317795bafba427effeb99d7967019d94cb")
    literal = lean.decode().split("def rows : ", 1)[1].split("def matchesRow", 1)[0]
    rows = [[int(n, 0) for n in vals] for vals in
            re.findall(r"\(([0-9]+), (0x[0-9a-f]+), ([0-9]+)\)", literal)]
    starts = {}
    begin = FIRST
    branches = 0
    guards = 0
    for name in LABELS:
        rec = info["modules"][name]
        end = begin+rec["size"]
        code = signed[begin:end]
        need(digest(code) == rec["text"], name)
        starts[name] = begin
        for i, (word,) in enumerate(iter_unpack("<I", code)):
            pc = begin+4*i
            to = branch(pc, word)
            if to is not None:
                need(begin <= to < end, ("branch leaves module", name, pc, to))
                branches += 1
            if word & 0xffe0001f == 0xd4200000:
                need(word == 0xd4200ac0, "BRK immediate")
                guards += 1
        begin = end
    need(begin == TEXT+unpack_from("<Q", signed, 216)[0] == 3165124, "text span")
    extracted = []
    for pc in range(TEXT, FIRST, 4):
        word, = unpack_from("<I", signed, pc)
        to = branch(pc, word)
        if word >> 26 == 37:
            label = SITES[len(extracted)]
            need(to == starts.get(label, label), "BL target")
            extracted.append([pc, word, to])
        elif to is not None:
            need(TEXT <= to < FIRST, "startup branch")
    need(extracted == rows == info["calls"] and len(rows) == len(SITES) == 24, "Lean table")
    for name, base in starts.items():
        record = info["variants"][name]
        need(record["growth"] in (40, 56) and
             record["moved"] == [p for p, w, t in rows if base < t < STUBS], "relocations")
    imports = sorted(line.split()[1] for line in run("/usr/bin/nm", "-n", exe).decode().splitlines()
                     if line.split()[0] == "U")
    need(imports == ["_read", "_write"], "libSystem")
    dyld = run("xcrun", "dyld_info", "-platform", "-imports", exe)
    need(re.search(rb"macOS\s+13\.0\s+27\.3", dyld) and dyld.count(b"(from libSystem)") == 2, "dyld")
    objdump = run("xcrun", "--find", "llvm-objdump").decode().strip()
    asm = run(objdump, "-d", "--no-show-raw-insn", exe)
    need(not re.search(rb"\b[wx]18\b|<unknown>|\t(?:svc|blr|udf|hvc|smc|\.\w+)\b", asm), "Darwin code")
    pos = TEXT
    for match in re.finditer(rb"(?m)^([a-f0-9]+):\s+(\S+)(.*)$", asm):
        addr, op, operands = match.groups()
        need(int(addr, 16) == BASE+pos, "complete disassembly")
        if FIRST <= pos < begin:
            need(not re.search(rb"\b[wx](?:19|2[0-8])\b", operands), "preserved registers")
        if op == b"br":
            need(pos in (STUBS+8, STUBS+20) and operands.strip() == b"x16", "import")
        if op == b"ret":
            need(not operands.strip(), "LR")
        pos += 4
        if pos == begin:
            pos = STUBS
    need(pos == STUBS+24, "stub extent")
    return dict(signed=SIGNED, unsigned=IMAGE, signature_check=True, calls=len(rows),
                imports=imports, modules=len(starts), internal_direct_branches=branches,
                brk_instructions=guards, module_instructions=(begin-FIRST)//4, text_bytes=begin-TEXT,
                gap_before_stubs=STUBS-begin, startup=digest(signed[TEXT:FIRST]),
                dyld_bss_offset=DATA, startup_instructions=(FIRST-TEXT)//4)


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)), sort_keys=True, indent=2))
