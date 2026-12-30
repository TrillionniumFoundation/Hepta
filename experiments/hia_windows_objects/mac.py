# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Repeat the Windows object audit on an already qualified arm64 Darwin host."""
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_win import Verifier, checked, shell, digest, need, corpus, replay, u32
from math_win import arithmetic


def main(typed, mach, three, regions, originals, records, hia, rebuilt, llvm, out):
    checked(typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    checked(mach/"proofs.py", "e0f1bf1f6cf3f5f2865545b67060a56744b407b98f61e8aca7cd549892afa1d4")
    checked(three/"inspect_three.py", "401639969003f4775415b395be195a2f10106d4dfe18c2c4bc07cd6084ba500c")
    sys.path[:0] = [str(typed), str(mach), str(three)]
    import a64
    import inspect_three
    import proofs
    g3 = rebuilt/"3"
    pins = {
        "host": "b6635fd7ed1993d03d402ecd08f1ff1db44edc1dc49f819ea24ff23bd63a1d2e",
        "modules.o": "c3faf8334460816fdf47bbdaf952be3c82afa7bd14c016090b32bd2327c130a4",
        "frontend": "0c1e845e8fa8ff61ce27ada8f5606ee49702acf5abe8f71163000fd9a054f04a",
        "emit": "0c05ad85852aa4c791fd3ea5f51893e27813266447ba4f2a059d22e9db9e9ba8",
        "lower": "90a2d26b56d1df414fbf9ae30a412f1e900ac354c5a05039ae92c0096823496e",
        "enum": "33b11cbfb3455f55dbba6c37397fed5434cb2614a07a6e1277eebab3273fa7a5",
    }
    for name, pin in pins.items():
        checked(g3/name, pin)
    stdio = rebuilt/"seed/stdio.o"
    checked(stdio, "ca71e75275e0d97a5a321b8750ad51e552b031bc18fed46de13cfd29c0878d0e")
    checked(hia, "65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec")
    out.mkdir(mode=0o700)
    os.chdir(out)
    os.environ.update(TMPDIR=str(out), CLANG_MODULE_CACHE_PATH=str(out/"cache"), LC_ALL="C")
    cc = shell(["xcrun", "-f", "clang"]).decode().strip()
    source = checked(HERE/"windows.hepta.inc", "c0f3eed8bb3f3d36e7261c5ef474b7d0f9ccf2325991d24a0ad2871e483e5378")
    obj = shell([g3/"host"], b"HIARUN01"+source)
    need(digest(obj) == "df79f7af29264e46fbd9b0249bc390f6e0fd6f54cb93d57d3167635a797020bc", "HIA Darwin writer")
    (out/"writer.o").write_bytes(obj)
    tool = out/"hia-coff"
    shell([cc, "-arch", "arm64", "-mmacosx-version-min=13.0", stdio, "writer.o", g3/"modules.o", "-o", tool])
    tools = [cc, llvm/"llvm-readobj", llvm/"llvm-objdump", llvm/"ld.lld"]
    verifier = Verifier(a64, tools, out, [tool])
    verifier.anchor()
    reference = checked(HERE/"cases.jsonl", "ccc5382a13e52f7830b61e727f3f48d69278e44741750025e3eff627485f42b3")
    routes = {r["path"]: r["route"] for r in map(json.loads, reference.splitlines())}

    def get_elf(row, raw):
        mode = routes[row["path"]]
        if mode == "three":
            legacy = shell([hia], raw)
            need(digest(legacy) == row["image"], "original Linux executable")
            old = legacy[8192:8192+row["text_bytes"]]
            names = inspect_three.indexed(raw, old)
            ends = [slot[2] for slot in names[1:]] + [len(old)]
            return a64.expected(old, [(n, pub, addr, end-addr) for (n, pub, addr), end in zip(names, ends)])
        need(mode in ("frontend", "direct", "lower", "enum"), "known route")
        core = raw if mode == "direct" else shell([g3/mode], raw)
        return shell([g3/"emit"], core)

    def synthetic(raw, three_buffer):
        if not three_buffer:
            return shell([g3/"emit"], shell([g3/"frontend"], raw))
        elf = shell([hia], raw)
        body = elf[8192:u32(elf, 96)]
        return a64.expected(body, [("f0", False, 0, len(body))])

    rows, stats = replay(verifier, corpus(regions, originals), records, routes, get_elf)
    (out/"cases.jsonl").write_bytes(rows)
    (out/"facts.json").write_text(json.dumps(stats, indent=2, sort_keys=True)+"\n")
    need(rows == reference, "all input, ELF, COFF, .text and DLL digests")
    arithmetic(verifier, synthetic, proofs.MATH, "mac")
    print(stats["cases_sha256"])


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
