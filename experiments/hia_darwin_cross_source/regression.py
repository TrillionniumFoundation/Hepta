# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Regression for the maker's original five targets and two Apple alias forms."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import SIGNED, invoke
from layout import digest,need
from session import checked


def compare(out, archive, wrappers, binding_dir, fixture, bulk, ledger):
    sys.path[:0] = [str(archive),str(wrappers),str(binding_dir)]
    import alias
    import replay
    import binding
    cmd = out/"hia-maker"
    checked(cmd,SIGNED)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",cmd],check=True,timeout=30)
    ref = checked(fixture/"expected.bin",alias.EXPECTED)
    records = list(map(json.loads,checked(ledger,
        "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12").splitlines()))
    hepta = replay.corpus(bulk,replay.BULK)
    runtime = replay.corpus(fixture/"runtime.xz",replay.RUNTIME)
    need(len(records) == len(hepta) == 604, "Hepta records")
    all_inputs = []
    for i,pos in enumerate(unpack_from("<796H",ref)):
        if i in (237,241):
            for name in alias.TARGETS:
                invoke(cmd,name+b"\n"+runtime[pos],75)
        else:
            all_inputs.append(runtime[pos])
    all_inputs.extend(src for row,src in zip(records,hepta) if row["group"]=="tree")
    need(len(all_inputs) == 1364,"input count")

    def test(pair):
        i,raw = pair
        row = bytearray(sha256(raw).digest())
        pos = 1592+212*i
        need(row == ref[pos:pos+32], "input")
        objects = []
        for name in alias.TARGETS:
            obj = alias.original(cmd,raw,name)
            row.extend(sha256(obj).digest()+pack("<I",len(obj)))
            objects.append(obj)
        need(row == ref[pos:pos+212], ("default objects",i))
        bound = []
        if binding.profile(raw):
            binding.proposal(raw,objects[0],b"hia_test_entry","f0",binding.STACK)
            for k in (2,3):
                data = alias.named(cmd,raw,alias.TARGETS[k],b"hia_test_entry",objects[k])
                bound.append(sha256(data).digest())
        return bytes(row),b"".join(bound)

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(test,enumerate(all_inputs)))
    aliases = b"".join(b for _,b in rows)
    need(len(aliases) == 1218*64,"eligible")
    return dict(records=1364,originals=6820,explicit_macho=2436,fragments_rejected=10,
                objects=digest(b"".join(a for a,_ in rows)),aliases=digest(aliases),
                application_executions=0)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
