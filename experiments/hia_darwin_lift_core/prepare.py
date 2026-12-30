# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Apply the native lift route to the verified word kit."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NEXT = "3e09cb4dda688de08ca4046785615307717b7a4f532dae5d9715134761eb1d0d"
IMAGE = "dbe10aae2a714dac0d9be2d46cb4c4ddb0830b28da40232fd8556ef169bff9c9"
SIGNED = "5dcb30b841d7dc8ebfbd1206da4033c9e5ffa2aea98fd21e342568e2bd915c71"


def extend(loop,boot,out):
    from hashlib import sha256
    source = (loop/"cold.py").read_bytes()
    if sha256(source).hexdigest() != "52858026d9ee0dcf0f95f90e25b1b0b2f5c13d7ee67a998b90cbd47c1d34017e":
        raise ValueError("word bootstrap")
    sys.path[:0] = [str(loop),str(boot)]
    import cold
    from source import apply
    pieces = cold.split(cold.read(loop/"round.stream",cold.STREAM))
    pieces[8] = apply(pieces[8],(HERE/"writer.patch").read_bytes())
    full = b"".join(pieces)
    cold.need(cold.digest(full) == NEXT,"extended stream")
    code = source.decode()
    for old,new in ((cold.STREAM,NEXT),(cold.IMAGE,IMAGE),(cold.SIGNED,SIGNED),
                    ("hia-word","hia-lift"),("482*4","532*4")):
        cold.need(code.count(old) == 1,"binding")
        code = code.replace(old,new)
    out.mkdir(mode=0o700)
    (out/"round.stream").write_bytes(full)
    (out/"cold.py").write_text(code)
    for name in ("bootstrap.py","seed.py"):
        (out/name).write_bytes((loop/name).read_bytes())


if __name__ == "__main__":
    extend(*(Path(s).resolve() for s in sys.argv[1:]))
