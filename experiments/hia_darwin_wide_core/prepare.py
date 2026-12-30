# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build a source-only extension over the preceding Darwin Core kit."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NEXT = "150fc48781f431db2e0f9556dd67c6578db39008af233cd7049da72edd031655"
IMAGE = "4cedf51131eb3ae3bf26f8e29bf0a9aa81a049fec4995af6bbf115986ee2b51e"
SIGNED = "77133f8e74e44b17813767af6484d6bba796f22a01d547227f100408b434f18f"


def digest(data):
    return sha256(data).hexdigest()


def prepare(previous,boot,out):
    sys.path.insert(0,str(previous))
    if digest((previous/"cold.py").read_bytes()) != "5b6d33c3835170362c9a57a8da436c082fd11713726d170e4ce9a45e999eb2b4":
        raise ValueError("previous compiler")
    import cold
    sys.path.insert(0,str(boot))
    import source
    stream = cold.read(previous/"round.stream","4ae1dc470ea00aa0c20fa2021965d9bc10d27adf015f1abc3342e94e1665f54e")
    parts = cold.split(stream)
    for index,role in ((8,"writer"),(9,"driver")):
        parts[index] = source.apply(parts[index],(HERE/(role+".patch")).read_bytes())
    raw = b"".join(parts)
    cold.need(digest(raw) == NEXT,"source identity")
    new = (previous/"cold.py").read_text()
    for old,replacement in ((cold.STREAM,NEXT),(cold.IMAGE,IMAGE),(cold.SIGNED,SIGNED),
                            ("412*4","424*4"),("hia-round","hia-room")):
        cold.need(new.count(old) == 1,"seed parameter")
        new = new.replace(old,replacement)
    out.mkdir(mode=0o700)
    (out/"round.stream").write_bytes(raw)
    (out/"cold.py").write_text(new)
    for name in ("bootstrap.py","seed.py"):
        (out/name).write_bytes((previous/name).read_bytes())


if __name__ == "__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
