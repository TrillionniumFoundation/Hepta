# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build the HIA binder from the checked assembler and verified HIA source."""
from pathlib import Path
from struct import pack_into
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import TOOL, need, digest

SOURCE = "2e964a060c968b82d50db7a10ed7a8060ecbe60cfa427cd5548994a70f3214f5"
OBJECT = "694baddbe18414f84adb908142ff0f184ef591abd09faa2f99b791f8189fabfd"


def build(cold,assembler,stream,dest):
    # The code section comes from the pinned, self-assembled g3. Materialize
    # its CLI layout with the HIA startup functions interpreted by seed.py.
    cold.pin(assembler,cold.IMAGE)
    need(digest(stream) == cold.STREAM,"module source")
    raw = cold.pin(HERE/"bind.hepta.inc",SOURCE)
    actual = cold.guest(assembler,raw)
    need(digest(actual) == OBJECT,"binder object")
    seed = cold.seed
    body = seed.encode(seed.parse(raw))
    n = len(body)
    need(actual[64:64+n] == body,"independent encoding")
    layout = seed.evaluator(seed.parse(seed.split(stream)[7]))
    scratch = bytearray(1<<20)
    pack_into("<Q",scratch,858112,240)
    used = n+8192
    out = bytearray((used+65535) & -65536)
    layout("f50",[out,scratch])
    need(layout("f34",[out,scratch]) == 1,"startup labels")
    layout("f1",[out,used,len(out)])
    out[8192:used] = actual[64:64+n]
    need(digest(out) == TOOL,"tool")
    with dest.open("xb") as fd:
        fd.write(out)
    cold.pin(dest,TOOL)
    dest.chmod(0o500)


if __name__ == "__main__":
    root,assembler,dest = (Path(x).resolve() for x in sys.argv[1:])
    sys.path.insert(0,str(root/"experiments/hia_arm64_cold_start"))
    import verify as cold
    build(cold,assembler,cold.assemble(root),dest)
