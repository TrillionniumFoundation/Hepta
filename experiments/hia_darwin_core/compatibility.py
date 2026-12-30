# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compatibility with the 419 seed and 97 fixed memory programs."""
from pathlib import Path
import json
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from identities import digest,read,need


def main(darwin,regions,previous,region,inputs,tool,out):
    read(darwin/"mac_replay.py","34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    for name,key in {
        "mac.py":"d1ecd9b5830a548e51784f3a74d2aa8086d1bfecc419c67d507abdcc9102d0a7",
        "groups.json":"4836c3256e5ac8b312d3ad6ad07ff9348fb0dfd6905f2c1bad0a0295dee2a250",
        "normal.c":"7d15203c8a359ebb03560cda8fa53182b205ff5d4e20550fe3073a98d22b5687",
        "probe_groups.py":"1283b0ac5722950e5294e9dce3dfabd0ac350dae734e66dd8231d7a91110eb7e",
        "fixed.py":"1c142d2f5b70f86271169656883c682047272c05815037e919b570ef1ece6038",
    }.items():
        read(regions/name,key)
    sys.path[:0]=[str(regions),str(darwin)]
    import mac_replay as old
    from mac import calls
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin",LC_ALL="C",TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    older={}
    for name in ("linux.self","mac.self"):
        packet=read(previous/name,old.PINS[name])
        older[name]=digest(old.invoke(tool,packet))
        need(older[name]==old.OUTPUT[name],name)
    result=calls(old,region,inputs,tool,out)
    need(result["native_normal_ledger"]=="12f3cfa893e1ab787ea08cd997e616beeb514b4e5efbfb1c6ffe80cfc2556676",
         "known memory results")
    print(json.dumps(dict(prior=older,memory=result),indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
