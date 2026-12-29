# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare native ELF products on fixed scheduling examples. Never load a product."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hoist as h
from qualify_hoist import EXAMPLE, WIDTHS
from rename import COMPILER, digest, invoke, pinned, require, wire


def text_section(image):
    """Read the single .text in the pinned compiler's x86-64 relocatable output."""
    require(image[:7] == b"\x7fELF\x02\x01\x01" and
            struct.unpack_from("<HH", image, 16) == (1, 62), "x86-64 ELF64 object")
    start, = struct.unpack_from("<Q", image, 40)
    width, count, strings = struct.unpack_from("<HHH", image, 58)
    layout = struct.Struct("<IIQQQQIIQQ")
    require(width == layout.size and 0 < strings < count, "section layout")
    sections = [layout.unpack_from(image, start+width*i) for i in range(count)]
    _, kind, _, _, offset, size, *_ = sections[strings]
    require(kind == 3, "section names")
    names = image[offset:offset+size]
    code, = [row for row in sections if names[row[0]:].split(b"\0", 1)[0] == b".text"]
    _, kind, flags, _, offset, size, *_ = code
    require(kind == 1 and flags & 4 and 0 < size <= len(image)-offset, "text section")
    return image[offset:offset+size]


def run(root, compiler, tool):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map, canonicalize_assembly
    pinned(compiler, COMPILER)
    pinned(tool, h.IMAGE)
    rows, original = [], []
    names = set()
    deltas = Counter()
    changed = 0

    def compare(raw, canonical):
        core = assemble_program(raw)
        require(core.canonical_bytes == assemble_program(canonical).canonical_bytes, "Core agreement")
        elf = invoke(compiler, raw)
        require(elf == invoke(compiler, canonical) == invoke(compiler, core.canonical_bytes),
                "native product agreement")
        text = text_section(elf)
        return [core.sha256, digest(elf), digest(text), len(text)]

    for version in range(6, 10):
        widths = WIDTHS.replace("\nfn run", "\nexports(run)\nfn run")
        for source, fn, before, selections in ((EXAMPLE, "mix", "sum", ["independent"]),
                                               (widths, "run", "base", "abcdefghijklmnorst")):
            raw = source.replace("program.v9", f"program.v{version}").encode()
            canonical = canonicalize_assembly(raw)["source"].encode()
            first = compare(raw, canonical)
            original.append([version, fn, first])
            for name in selections:
                candidate, report = h.checked(tool, raw, *assemble_program_with_map(raw),
                                              fn, name, before)
                v1, _ = h.checked(tool, canonical, *assemble_program_with_map(canonical),
                                  fn, name, before)
                require(canonicalize_assembly(candidate)["source"].encode() == v1, "surface order")
                last = compare(candidate, v1)
                require(last[0] == report["core_sha256"], "permuted order")
                changed += int(first[2] != last[2])
                deltas[str(last[3]-first[3])] += 1
                opcode = report["evidence"]["moving_opcode"]
                names.add(opcode)
                rows.append([version, fn, name, before, opcode, last])
    require(names == h.PURE, "coverage")
    pinned(compiler, COMPILER)
    pinned(tool, h.IMAGE)
    return dict(schema="hepta.experimental.hia.hoist-products.v1", compiler=COMPILER, mover=h.IMAGE,
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("hoist_products.py", "hoist.py", "qualify_hoist.py", "hoist-example.hia.inc")},
                original_programs=len(original), reordered_programs=len(rows),
                core_versions=[6, 7, 8, 9], opcodes=len(names),
                matching_v1_v2_core_products=len(original)+len(rows),
                compiler_invocations=3*(len(original)+len(rows)), text_changed=changed,
                text_size_deltas=deltas, ordered_checks=digest(wire([original, rows])),
                example_v9=dict(before=original[-2][2], after=rows[-19][-1],
                                fields=["core_sha256", "elf_sha256", "text_sha256", "text_bytes"]),
                products_loaded=False, programs_executed=False, speedup_claimed=False)


if __name__ == "__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     indent=2, sort_keys=True))
