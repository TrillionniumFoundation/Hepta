# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only approved HIA compilers run. No application from the corpus is executed."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import lzma
import os
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model_win import (need, digest, parse_elf, rebuild, coff, reverse, check_disassembly,
                       inspect_pe, u32, words, encoded_frame, GUARD, STOP, PROBE)


def shell(argv, data=b""):
    return subprocess.run(argv, input=data, check=True, stdout=subprocess.PIPE, timeout=90).stdout


def checked(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, path.name)
    return raw


class Verifier:
    def __init__(self, a64, tools, out, compiler):
        self.a64 = a64
        self.cc, self.readobj, self.objdump, self.lld = tools
        self.compiler = compiler
        self.out = out

    def anchor(self):
        obj = self.out/"oracle.obj"
        shell([self.cc, "--target=aarch64-pc-windows-msvc", "-c", HERE/"oracle.S", "-o", obj])
        raw = obj.read_bytes()
        need(raw[:4] == b"\x64\xaa\x05\0" and raw[140:148] == b".xdata\0\0", "Clang unwind anchor")
        at, size = u32(raw, 160), u32(raw, 156)
        need(raw[at:at+size] == encoded_frame(48, 1, [24, 36]), "stack and epilog encoding")

    def check(self, raw, three, label):
        old, syms = parse_elf(raw, self.a64)
        text, spans, names = rebuild(old, syms, three)
        obj = shell(self.compiler, raw)
        need(obj == coff(text, spans, names), ("all HIA COFF bytes", label))
        need(reverse(obj, three) == old, ("inverse", label))
        need(text.count(STOP) == old.count(GUARD) and GUARD not in text, "trap rewrite")
        base = self.out/"case.obj"
        dll = self.out/"case.dll"
        base.write_bytes(obj)
        names_out = sorted(n for n, public, _ in names if public)
        pe = [self.lld, "-flavor", "link", "/machine:arm64", "/dll", "/noentry", "/nodefaultlib",
              "/opt:noref,noicf", "/timestamp:0", "/out:"+str(dll)]
        shell(pe+["/export:"+n for n in names_out]+[base])
        image = dll.read_bytes()
        linked = inspect_pe(image, obj, names)
        need(linked == text, "PE section")
        listing = shell([self.objdump, "-d", "--no-show-raw-insn", base])
        facts = check_disassembly(listing, linked, spans)
        unwind = shell([self.readobj, "--unwind", base])
        need(unwind.count(b"RuntimeFunction {") == len(spans), "runtime function count")
        need([int(v) for v in re.findall(rb"FunctionLength: (\d+)", unwind)] ==
             [end-start for start, end, _, _ in spans], "LLVM lengths")
        starts = [s//4 for _, _, _, scopes in spans for s in scopes]
        need([int(v) for v in re.findall(rb"StartOffset: (\d+)", unwind)] == starts, "LLVM scopes")
        need([int(v) for v in re.findall(rb"EpilogueStartIndex: (\d+)", unwind)] ==
             [3*p for _, _, p, scopes in spans for _ in scopes], "LLVM code indices")
        need(unwind.count(b"0xc100 ") == sum(p for _, _, p, _ in spans), "LLVM allocations")
        facts.update(objects=1, named=len(names), public=len(names_out), runtime_functions=len(spans),
                     guards=old.count(GUARD), probes=text.count(PROBE), returns=len(starts),
                     extended=sum(len(s) > 31 for _, _, _, s in spans),
                     old_text=len(old), text=len(text), coff=len(obj), pe=len(image))
        row = dict(path=label, old=digest(raw), coff=digest(obj), text=digest(text), dll=digest(image),
                   exports=names_out, frames=len(spans), epilogues=len(starts))
        return row, facts, names, linked


def corpus(records, root):
    manifest = checked(records, "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    framed = lzma.decompress(root.read_bytes()) if root.is_file() else None
    at = 0
    for line in manifest.splitlines():
        r = json.loads(line)
        if framed is not None:
            n = u32(framed, at)
            src = framed[at+4:at+4+n]
            at += 4+n
        if r["group"] == "tree":
            if framed is None:
                src = (root/r["path"]).read_bytes()
            need(digest(src) == r["source"], r["path"])
            yield r, src
    need(framed is None or at == len(framed), "trailing input")


def replay(verifier, cases, objects, route, get_elf):
    logs = json.loads(checked(objects, "eb82c01329aa63f038e86069c57a12992d14a3052b9625f3110888428a744725"))
    seen = set()
    totals = {"three": Counter(), "typed": Counter()}
    hashes = []
    for row, src in cases:
        path = row["path"]
        need(path not in seen, "duplicate corpus entry")
        seen.add(path)
        raw = get_elf(row, src)
        need(digest(raw) == logs["cases"][path]["object"], ("ELF digest", path))
        entry, facts, _, _ = verifier.check(raw, row["new"] == 0, path)
        entry["source"] = row["source"]
        entry["route"] = "three" if row["new"] == 0 else route.get(path, "typed")
        totals["three" if row["new"] == 0 else "typed"].update(facts)
        hashes.append(entry)
    need(seen == set(logs["cases"]) and len(seen) == 570, "coverage")
    need([totals[n]["objects"] for n in ("three", "typed")] == [457, 113], "partition")
    raw = "".join(json.dumps(row, sort_keys=True, separators=(",", ":"))+"\n" for row in hashes).encode()
    return raw, dict(totals=totals, cases_sha256=digest(raw))
