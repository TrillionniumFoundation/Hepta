# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate an HIA object packer with four explicit source rebuild paths."""
from hashlib import sha256
from pathlib import Path
import sys


def generate(root):
    path = root / "experiments/hia_dispatch_791/author.py"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "e4d5c3627f306828b86200f6c6afa1b15d07c23cd5ca08c564d987bb753b1e28":
        raise ValueError("assembler template drift")
    base = raw.decode().replace('    generator = dict(__name__="dispatch_packer")', '    return source')
    factory = {"__name__": "rebuild_factory"}
    exec(compile(base, str(path), "exec"), factory)
    text = factory["generate"](root)

    def edit(old, new, count=1):
        nonlocal text
        if text.count(old) != count:
            raise ValueError((old, text.count(old), count))
        text = text.replace(old, new)

    # 24 rel32 entries [8,584), 33 labels [648,912), branch table [1024,4232).
    edit("4096", "8192", 2)
    edit("key > 31", "key > 33")
    edit("576 + key", "640 + key", 2)
    for old, new, count in ((832,1024,3),(840,1032,2),(848,1040,2)):
        edit("w, "+str(old), "w, "+str(new), count)
    edit("mode > 16:", "mode > 18:")
    edit("count = 18", "count = 20")
    edit("load_word(w, 0) != 22:", "load_word(w, 0) != 24:")
    edit("LEGACY='hia_legacy',", "LEGACY='hia_legacy', PRIOR='hia_prior', CPACK='hia_cpack',")
    edit("sym(o, symbols, 17, LEGACY, 0, 0)", """sym(o, symbols, 17, LEGACY, 0, 0)
        sym(o, symbols, 18, PRIOR, 0, 0)
        sym(o, symbols, 19, CPACK, 0, 0)""")
    edit("sym(o, symbols, 1, LEGACY, 1, end - start)", """sym(o, symbols, 1, LEGACY, 1, end - start)
        if mode == 17:
            sym(o, symbols, 1, PRIOR, 1, end - start)
        if mode == 18:
            sym(o, symbols, 1, CPACK, 1, end - start)""")
    edit("HIAXKL06", "HIAXKL07")
    edit("PACKED=31,", """PACKED=31, PRIOR_BRANCH=32, CROSS_BRANCH=33,
                  PRIOR_REQUEST=int.from_bytes(b'HIAXKL06', 'little'),
                  CROSS_REQUEST=int.from_bytes(b'HIACRS01', 'little'),
                  DUAL_BUILD=int.from_bytes(b'HIABLD03', 'little'),
                  CROSS_BUILD=int.from_bytes(b'HIACRS04', 'little'),""")
    # Keep the 1 MiB ordinary input limit. Only the four explicitly selected
    # source streams may use the 8 MiB input area. Relocate cursor and transients.
    edit("48 * MIB", "52 * MIB")
    edit("4 * MIB + 1)", "8 * MIB + 1)")
    edit('x86("49 81 fd 00 00 40 00")', 'x86("49 81 fd 00 00 80 00")')
    match = """    x86("48 b8")
    pc = emit(o, pc, 8, NEW_BUNDLE)
    x86("49 39 04 24")
    pc = branch(o, w, pc, 4, BUILD)"""
    edit(match, "\n".join(match.replace("NEW_BUNDLE", label) for label in
                          ("NEW_BUNDLE", "DUAL_BUILD", "CROSS_BUILD")))
    edit("    pc = immediate(o, pc, 0, 14)\n    pc = immediate(o, pc, 1, 17)", """    pc = immediate(o, pc, 0, 17)
    pc = immediate(o, pc, 1, 14)""")
    edit('    x86("41 80 7c 24 07 32")\n    x86("0f 44 c1")', '''    x86("41 80 7c 24 07 31")
    x86("0f 44 c1")
    pc = immediate(o, pc, 1, 19)
    x86("41 80 7c 24 07 33")
    x86("0f 44 c1")''')
    before, build = text.split("    label(w, BUILD, pc)")
    build = build.replace("address(o, pc, 1, 4)", "address(o, pc, 1, 48)")
    build = build.replace("address(o, pc, 2, 4)", "address(o, pc, 2, 48)")
    text = before+"    label(w, BUILD, pc)"+build
    edit("pc, 3, 5, 6, 1)", "pc, 3, 49, 50, 1)")
    edit("    pc = branch(o, w, pc, 4, OLD_PACK)", """    pc = branch(o, w, pc, 4, OLD_PACK)
    x86("41 80 7c 24 07 32")
    pc = branch(o, w, pc, 4, PRIOR_BRANCH)
    x86("41 80 7c 24 07 34")
    pc = branch(o, w, pc, 4, CROSS_BRANCH)""")
    edit("    label(w, OLD_PACK, pc)", '''    label(w, PRIOR_BRANCH, pc)
    x86("48 b8")
    pc = emit(o, pc, 8, PRIOR_REQUEST)
    x86("49 89 07")
    pc = call_buffer(o, w, pc, 18, 13, 15, 2, 1)
    pc = branch(o, w, pc, 16, PACKED)
    label(w, CROSS_BRANCH, pc)
    x86("48 b8")
    pc = emit(o, pc, 8, CROSS_REQUEST)
    x86("49 89 07")
    pc = call_buffer(o, w, pc, 19, 13, 15, 2, 1)
    pc = branch(o, w, pc, 16, PACKED)
    label(w, OLD_PACK, pc)''')
    generator = {"__name__": "dual_packer"}
    exec(compile(text, str(path), "exec"), generator)
    return generator["generate"](root).replace(b" selfhost_exec\n", b" dual_packer\n", 1)


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
