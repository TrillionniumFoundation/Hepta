# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Apply the loop extension to the wide kit. All four cold-start files remain text."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NEXT = "6f828a7fbc86f1be3a996ee524e7d46575fac348ead729d33e5398c380124450"
IMAGE = "c93f5fcac51008e0199f609e55d7a4b29626375e2c2ac76f37255212f68153bd"
SIGNED = "95256f3dcb015392e53dd678b4d9714ee6707d237f6aed7a66ae8819cfe8119d"


def extend(wide,boot,out):
    from hashlib import sha256
    source = (wide/"cold.py").read_bytes()
    if sha256(source).hexdigest() != "d72580e874e3db446f9a388d2b70f44a1985b8e6f3f19ba515610cccf427c057":
        raise ValueError("wide bootstrap")
    sys.path[:0] = [str(wide),str(boot)]
    import cold
    from source import apply
    pieces = cold.split(cold.read(wide/"round.stream",cold.STREAM))
    pieces[8] = apply(pieces[8],(HERE/"cycle-writer.patch").read_bytes())
    full = b"".join(pieces)
    cold.need(cold.digest(full) == NEXT,"extended stream")
    code = source.decode()
    for old,new in ((cold.STREAM,NEXT),(cold.IMAGE,IMAGE),(cold.SIGNED,SIGNED),
                    ("424*4","482*4"),("hia-room","hia-cycle")):
        cold.need(code.count(old) == 1,"binding")
        code = code.replace(old,new)
    out.mkdir(mode=0o700)
    (out/"round.stream").write_bytes(full)
    (out/"cold.py").write_text(code)
    for name in ("bootstrap.py","seed.py"):
        (out/name).write_bytes((wide/name).read_bytes())


if __name__ == "__main__":
    extend(*(Path(s).resolve() for s in sys.argv[1:]))
