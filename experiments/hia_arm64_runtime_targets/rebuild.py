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
from emit import IMAGE, check as checked, need, digest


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
    need(text[5] == 200 + sum(map(len, chunks)), "bridge size")
    return obj[text[4]:text[4]+200]


def main(root, expanded, region, layout, boot, assembler, windows, prior, out):
    sys.path[:0] = [str(root), str(expanded), str(layout), str(boot)]
    import layout4
    from hepta.hia_agent_assembly import assemble_program
    checked(boot/"boot_layout.py", "6b8ae2c992651528d31b1995602505f5fdd6a0568db69201f3e466abb832f060")
    import boot_layout as wide
    ext, model, cli = layout4.setup(root, region)
    images = [checked(assembler, "b10549c9e963ed4b03b514d6da76cb6024a6b234018d34fa391d7f58ccb4d910")]
    components = {}
    for name in ("wide", "combine", "driver", "windows"):
        if name == "wide":
            raw = (boot/"wide.hepta.inc").read_bytes()
            need(wide.source(root, ext, cli) == raw, "wide")
        else:
            cmd = ([HERE/"combine.py", root] if name == "combine" else
                   [HERE/"adapters.py", root, prior, windows, name])
            raw = (HERE/(name+".hepta.inc")).read_bytes()
            rebuilt = subprocess.check_output([sys.executable, "-IB", *cmd], timeout=90)
            need(rebuilt == raw, ("author", name))
        standard, text = model(raw)
        expected = (standard if name == "wide" else
                    wide.image(cli, text) if name == "combine" else layout4.image4(cli, text))
        need((out/name).read_bytes() == expected, ("component bytes", name))
        components[name] = dict(source=digest(raw), core=assemble_program(raw).sha256,
                                image=digest(expected), body=digest(text), text=len(text))
        if name in ("driver", "windows"):
            images.append(expected)
    chunks = [blob[8192:unpack_from("<Q", blob, 96)[0]] for blob in images]
    glue = reference(chunks)
    final = bytearray(wide.image(cli, glue+b"".join(chunks), True))
    # A separate 4 MiB output arena sits above the original hia-as tool's work areas.
    pack_into("<Q", final, 160, 0x4d00000+0x400000-0x500000)
    need(checked(out/"hia-target", IMAGE) == final, "whole hia-target image")
    print(json.dumps(dict(components=components, image=digest(final), bytes=len(final),
                          bridge=digest(glue), input=digest(images[0])), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
