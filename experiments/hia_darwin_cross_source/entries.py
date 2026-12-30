# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use Clang as an independent check on the fixed startup encodings only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE = Path(__file__).resolve().parent


def generate(compiler_ref, command_ref, role):
    sys.path[:0] = [str(compiler_ref), str(command_ref)]
    if role == "entry":
        import reference
        reference.HERE = HERE
        return reference.reference()
    if role != "cross":
        raise ValueError("role")
    import model
    # The standalone dispatcher uses different PC-relative imports and a bigger BSS.
    model.STUBS = 0x680000-64

    with TemporaryDirectory() as tmp:
        model.HERE = Path(tmp)
        (model.HERE/"entry.S").write_bytes((HERE/"cross.S").read_bytes())
        return model.bridge()


if __name__ == "__main__":
    print(json.dumps(generate(*(Path(s).resolve() for s in sys.argv[1:3]),sys.argv[3]),
                     separators=(",",":")))
