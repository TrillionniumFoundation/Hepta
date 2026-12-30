# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare complete helper images and the HIA packer's resolved BL displacements."""
import json
from pathlib import Path
from struct import unpack_from, pack_into
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import IMAGE, checked, need, digest


def reference(chunks):
    src = (HERE/"bridge.S").read_text()
    for name, blob in zip(("source", "targets", "windows"), chunks, strict=True):
        src += f"\n{name}:\n    .space {len(blob)}\n"
    obj = subprocess.check_output(["clang-21", "-target", "aarch64-linux-gnu", "-c", "-x", "assembler",
                                   "-", "-o", "-"], input=src.encode(), timeout=12)
    table, = unpack_from("<Q", obj, 40)
    sections = [unpack_from("<IIQQQQIIQQ", obj, table+64*i) for i in range(unpack_from("<H", obj, 60)[0])]
    need(not any(s[1] in (4, 9) for s in sections), "unresolved relocation")
    text, = [s for s in sections if s[1] == 1 and s[2] == 6]
    need(text[5] == 172 + sum(map(len, chunks)), "bridge size")
    return obj[text[4]:text[4]+172]


def main(root, expanded, region, layout, fusion, assembler, windows, out):
    sys.path[:0] = [str(root), str(expanded), str(layout), str(fusion)]
    import layout4
    from hepta.hia_agent_assembly import assemble_program
    checked(fusion/"large.py", "93d511d2556da857a842daa6e9fffbe8efc3691882d4f1de11cdef9c3d140823")
    import large
    ext, model, cli = layout4.setup(root, region)
    images = [checked(assembler, "5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf")]
    components = {}
    for name in ("large", "combine", "driver", "windows"):
        if name == "large":
            raw = (fusion/"large.hepta.inc").read_bytes()
            need(large.source(root, ext, cli) == raw, "large")
        else:
            owner, generator = (windows, "author_windows") if name == "windows" else (HERE, name)
            raw = (owner/(name+".hepta.inc")).read_bytes()
            rebuilt = subprocess.check_output([sys.executable, "-IB", owner/(generator+".py"), root],
                                              timeout=90)
            need(rebuilt == raw, ("author", name))
        standard, text = model(raw)
        expected = (standard if name == "large" else
                    large.image(cli, text) if name == "combine" else layout4.image4(cli, text))
        need((out/name).read_bytes() == expected, ("component bytes", name))
        components[name] = dict(source=digest(raw), core=assemble_program(raw).sha256,
                                image=digest(expected), body=digest(text), text=len(text))
        if name in ("driver", "windows"):
            images.append(expected)
    chunks = [blob[8192:unpack_from("<Q", blob, 96)[0]] for blob in images]
    glue = reference(chunks)
    final = bytearray(large.image(cli, glue+b"".join(chunks), True))
    # A separate 4 MiB output arena sits above the original hia-as tool's work areas.
    pack_into("<Q", final, 160, 0x1300000+0x400000-0x500000)
    need(checked(out/"hia-target", IMAGE) == final, "whole hia-target image")
    print(json.dumps(dict(components=components, image=digest(final), bytes=len(final),
                          bridge=digest(glue), input=digest(images[0])), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
