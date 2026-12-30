# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise only two pinned, hand-reviewed arithmetic fixtures."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_win import digest, need, shell, checked


def arithmetic(verifier, convert, typed_src, system):
    need(digest(typed_src) == "14a5be01c788c78f382c1d77ab2c776ab017fd0c67daad6ea0442f800c339b78", "typed fixture")
    short = checked(HERE/"length_sum.hia.inc", "b12892a7d9cfb0d3bcfcfc4ae722cdf063de8b4b5703a24ca1184833d5b8d77a")
    out = verifier.out
    apple = system == "mac"
    pre = "_" if apple else ""
    asm = [".text", ".p2align 2"]
    result = {}
    chunks = []
    for name, raw, three in (("math", typed_src, False), ("sum", short, True)):
        elf = convert(raw, three)
        row, _, names, linked = verifier.check(elf, three, name)
        expected = ("a6311afbe10bdd9f63acac697afd43e28b4051d5abd00b300a16a7e00b227ba1" if three else
                    "fbf4662e154b91409485790db85f7ea9c1d1dda35969aec6b7ed01922fb4fa72")
        need(digest(linked) == expected, "reviewed function body")
        chunks.append(linked)
        result[name] = row
        if name == "math":
            nativeobj = out/"math.obj"
            nativeobj.write_bytes((out/"case.obj").read_bytes())
        if three:
            need(names == [("f0", False, 0)], "private label")
            names = [("length_sum", True, 0)]
        path = name+".bin"
        (out/path).write_bytes(linked)
        public = sorted((offset, label) for label, export, offset in names if export)
        need(public[0][0] == 0, "first exported offset")
        ends = [p for p, _ in public[1:]] + [len(linked)]
        for (offset, label), end in zip(public, ends):
            asm.extend([".globl "+pre+label, pre+label+":",
                        f'.incbin "{path}", {offset}, {end-offset}'])
    caller = HERE/"caller.c"
    common = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-ffreestanding"]
    cc = verifier.cc
    shell([cc, "--target=aarch64-pc-windows-msvc", *common, "-c", caller, "-o", "caller.obj"])
    shell([verifier.lld, "-flavor", "link", "/machine:arm64", "/dll", "/noentry", "/nodefaultlib",
           "/opt:noref,noicf", "/timestamp:0", "/out:caller.dll", "/export:verify_math",
           "math.obj", "caller.obj"])
    image = (out/"caller.dll").read_bytes()
    need(image.count(chunks[0]) == 1, "unchanged PE arithmetic code")
    symbols = shell([verifier.readobj, "--coff-exports", "--coff-imports", "caller.dll"])
    need(symbols.count(b"Name: verify_math") == 1 and b"Import {" not in symbols, "PE caller")
    maps = (HERE/"preserved.S").read_text()
    if not apple:
        maps = maps.replace("_test_preserved", "test_preserved").replace("_add_low", "add_low")
        maps += "\n.globl _start\n_start:\n    bl main\n    mov x8, #93\n    svc #0\n"
    (out/"math.S").write_text("\n".join(asm)+"\n"+maps)
    target = [] if apple else ["--target=aarch64-linux-gnu", "-nostdlib", "-static", "-fuse-ld=lld"]
    shell([cc, *target, *common, caller, "math.S", "-o", "arithmetic"])
    final = (out/"arithmetic").read_bytes()
    need(all(final.count(blob) == 1 for blob in chunks), "unchanged PE text in arithmetic harness")
    shell(["./arithmetic"] if apple else ["qemu-aarch64", "./arithmetic"])
    result.update(typed_calls=65536+2+512, high_bits=3, length_calls=65, register_check_calls=1, pe_caller=digest(image),
                  host=system, windows_execution=False)
    (out/"arithmetic.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")
    print(json.dumps(result, sort_keys=True, indent=2))
