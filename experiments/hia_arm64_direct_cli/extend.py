# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recreate the CLI writer delta using the project's source authoring tools."""
import difflib
from pathlib import Path
import re
import sys

PREAMBLE = (0xf144003f,0x540007e8,0xf100103f,0x54000169,0xb9400006,
            0x528d8c67,0x72a14d27,0x6b0700df,0x540000c1,0x91001000,
            0xd1001021,0xd2a00203,0xaa0303e5)


def generate(root,scratch):
    sys.path.insert(0,str(root/"experiments/hia_arm64_platform_boot"))
    from runpy import run_path
    from types import SimpleNamespace
    old = SimpleNamespace(**run_path(str(root/"experiments/hia_arm64_platform_boot/author.py")))
    import start
    original = start.pieces(root)[8]
    old.generate(root,scratch)
    import object_writer
    import source
    writer = object_writer.PROGRAM
    start.need(object_writer.source(root) == original,"old writer")
    head,body = writer.split("def bridge(o:mutbuf,w:mutbuf) -> u64:\n")
    head = old.rewrite(head,"cursor = 9056","cursor = 9104")
    lines = body.splitlines(True)
    start.need(lines[0:2] == ["    word(o,8192,0xf144003f)\n","    word(o,8196,0x54000668)\n"],"head")
    extra = "".join(f"    word(o,{8192+4*i},{ins:#x})\n" for i,ins in enumerate(PREAMBLE))
    extra += "    word(o,8244,0x14000000 | ((load_word(w,56)-8244) >> 2))\n"
    moved,n = re.subn(r"(?<=,)([89]\d\d\d)(?=,)",lambda m:str(int(m[0])+48),"".join(lines[2:]))
    start.need(n == 214,"bridge")
    object_writer.PROGRAM = head+"def bridge(o:mutbuf,w:mutbuf) -> u64:\n"+extra+moved
    changed = object_writer.source(root)
    data = difflib.diff_bytes(difflib.unified_diff,original.splitlines(True),changed.splitlines(True),
                              b"a/writer",b"b/writer",n=0)
    delta = b"".join(data)
    start.need(source.apply(original,delta) == changed,"delta")
    (scratch/"writer.patch").write_bytes(delta)
    print(start.digest(delta),start.digest(changed))


if __name__ == "__main__":
    generate(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
