# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Apply the explicit FP64 schema extension to the loop kit. All four cold-start files remain text."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NEXT = "e596f9b4df0bfae82a3a41bf36df6c700962bcaef46e4bc109e27e99f9c2257c"
IMAGE = "2cfd0ce91b4dcb15b0183eb8858df99d39ea542fadb3832614614905d96ff8bb"
SIGNED = "c85fbbe7e499c22b398640ec21b9cedf42a2965f07a300ad4d06e589b227f31f"


def extend(loop,boot,out):
    from hashlib import sha256
    source = (loop/"cold.py").read_bytes()
    if sha256(source).hexdigest() != "eb0053f50378d75c742d3190ba5bfb56514200fb126866a42a6f18fda56ed977":
        raise ValueError("loop bootstrap")
    sys.path[:0] = [str(loop),str(boot)]
    import cold
    from source import apply
    pieces = cold.split(cold.read(loop/"round.stream",cold.STREAM))
    for i,role in ((6,"front"),(9,"render")):
        pieces[i] = apply(pieces[i],(HERE/(role+".patch")).read_bytes())
    full = b"".join(pieces)
    cold.need(cold.digest(full) == NEXT,"extended stream")
    code = source.decode()
    for old,new in ((cold.STREAM,NEXT),(cold.IMAGE,IMAGE),(cold.SIGNED,SIGNED),
                    ("hia-cycle","hia-word")):
        cold.need(code.count(old) == 1,"binding")
        code = code.replace(old,new)
    out.mkdir(mode=0o700)
    (out/"round.stream").write_bytes(full)
    (out/"cold.py").write_text(code)
    for name in ("bootstrap.py","seed.py"):
        (out/name).write_bytes((loop/name).read_bytes())


if __name__ == "__main__":
    extend(*(Path(s).resolve() for s in sys.argv[1:]))
