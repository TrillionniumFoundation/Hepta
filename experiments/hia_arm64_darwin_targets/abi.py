# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read only the pinned, locally built Mach-O HIA command and its eleven compiler modules."""
from collections import Counter
import json
from pathlib import Path
import re
from struct import iter_unpack, unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assemble import checked, digest, need, run, body
from replay import IMAGE


def main(folder):
    tool = folder/"hia-target"
    raw = checked(tool, IMAGE)
    run(["/usr/bin/codesign", "--verify", "--strict", tool])
    symbols = {}
    external = []
    for line in run(["/usr/bin/nm", "-n", tool]).decode().splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[0] == "U":
            external.append(fields[1])
        else:
            addr, _, name = fields
            symbols[name] = int(addr, 16)
    need(sorted(external) == ["___stdinp", "___stdoutp", "_ferror", "_fflush", "_fread", "_fwrite"],
         "stdio imports")
    region = symbols["_staging"]
    need(region % 16384 == 0 and region >= symbols["_work"]+(4 << 20) and
         symbols["_work"] >= symbols["_output"]+(4 << 20) and
         symbols["_output"] >= symbols["_input"]+(1 << 20)+1, "storage in order")
    base = symbols["_main"]
    text = body(raw, 2)
    first = symbols["_hia_request"]
    names = {symbols[f"_hia_mod{i:02d}"]: i for i in range(11)}
    bridge = text[first-base:min(names)-base]
    calls = []
    for i, (word,) in enumerate(iter_unpack("<I", bridge)):
        if word >> 26 == 37:
            delta = ((word & 0x3ffffff) ^ 0x2000000)-0x2000000
            to = first+4*(i+delta)
            if to in names:
                calls.append(names[to])
            else:
                need(first <= to < min(names), "bridge call target")
    need(calls == [9, 9, 10, 0, 1, 2, 3, 4, 5, 6, 7, 8], "external BL destinations")
    need(unpack_from("<4I", bridge, 0) == (0xa9bb7bfd, 0x910003fd, 0xf90027fc, 0xaa0603fc),
         "FP and staging base save")
    need(unpack_from("<3I", bridge, 212) == (0xf94027fc, 0xa8c57bfd, 0xd65f03c0),
         "restore x28, FP and LR")
    objdump = run(["xcrun", "--find", "llvm-objdump"]).decode().strip()
    total = Counter()
    for addr, i in names.items():
        module = folder/f"m{i:02d}.o"
        code = body(module.read_bytes(), 1)
        need(text[addr-base:addr-base+len(code)] == code, "module target address")
        asm = run([objdump, "-d", "--no-show-raw-insn", module])
        need(not re.search(rb"\b[wx](?:1[89]|2[0-8])\b|<unknown>|\t(?:svc|br|blr|udf|hvc|smc|\.\w+)\b",
                           asm), "platform register or unrecognized control transfer")
        offsets = re.findall(rb"(?m)^\s*([a-f0-9]+):\s+[a-z0-9.]+\b", asm)
        need(len(offsets)*4 == len(code) and
             all(int(n, 16) == 4*k for k, n in enumerate(offsets)), "complete disassembly")
        total.update(modules=1, instructions=len(offsets))
    print(json.dumps(dict(compiler=IMAGE, apple_signature_check=True, module_calls=calls,
                          imports=sorted(external), staging_bytes=81 << 20,
                          span_before_modules=len(bridge), bridge_span_sha=digest(bridge),
                          counts=total), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
