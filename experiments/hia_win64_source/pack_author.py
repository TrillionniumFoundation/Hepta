# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the two-stage static HIA link, preserving upstream stdio and limits."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

CALLS=r'''
def pipeline(o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = start
    label(w, PROCESS, pc)
    x86("4d 89 e7")  # R15 points to the raw source.
    # HIA text -> Core, then Core -> Win64 COFF. Reuse no live arena.
    pc = transform(o, w, pc, 2, 1, 2, 3)
    pc = transform(o, w, pc, 3, 5, 6, 3)
    x86("4d 89 ee")  # output length for the existing stdio routine
    return pc
'''


def generate(root):
    path=root/"experiments/hia_all_pipeline/author.py"
    if sha256(path.read_bytes()).hexdigest()!="cff8231dddf4d129495807494fb211ed9069b47d583d08f5d94f691a042ad120":
        raise ValueError("unexpected upstream pack writer")
    gen=runpy.run_path(str(path))["generate"]
    pack=gen.__globals__["PACK"]
    pack=pack[:pack.index("        sym(o, symbols, 2, PREFIX")] + r'''        sym(o, symbols, 2, FRONTEND, 0, 0)
        sym(o, symbols, 3, BACKEND, 0, 0)
    else:
        if mode == 1:
            sym(o, symbols, 1, FRONTEND, 1, end - start)
        if mode == 2:
            sym(o, symbols, 1, BACKEND, 1, end - start)
''' + pack[pack.index("    k = 0\n    while k < rela_size"):]
    pack=pack[:pack.index("\ndef pipeline(")] + CALLS + pack[pack.index("\ndef output("):]
    for old,new in (("mode > 9","mode > 2"),("count = 11","count = 4"),
                    ("load_word(w, 0) != 12","load_word(w, 0) != 2"),
                    ("35 * MIB","9 * MIB")):
        if pack.count(old)!=1:
            raise ValueError("packer changed")
        pack=pack.replace(old,new)
    gen.__globals__["PACK"]=pack
    return gen(root)


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
