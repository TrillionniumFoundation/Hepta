# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use the exact self-rebuilding compiler in a fresh local copy of the reviewed stdio stack."""
from pathlib import Path
import json
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import SIGNED,checked,digest,need


def compare(host,previous,runtime,syntax,transport,trace,out):
    sys.path.insert(0,str(previous))
    import session
    checked(host)
    before = session.EXPECTED["hia-cross"]
    need(before == "0c4f9dab5777283fb5bc483af15809f20cbaa6a7446035956319eaa634950861","previous")
    out.mkdir(mode=0o700)
    for role,key in session.EXPECTED.items():
        session.checked(runtime/role,key)
        shutil.copy2(host if role == "hia-cross" else runtime/role,out/role)
    session.EXPECTED["hia-cross"] = SIGNED
    session.install(out,syntax,runtime)
    receipt = session.test(out,syntax,transport,trace)
    need(receipt["requests"] == 412,"fixture count")
    return receipt


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(s).resolve() for s in sys.argv[1:])),sort_keys=True,indent=2))
