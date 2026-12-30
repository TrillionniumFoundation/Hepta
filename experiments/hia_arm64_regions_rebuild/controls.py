# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise the rebuilt Linux command on the exact region controls."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed as k
from probe_groups import records,CONTROL


def main(dual,source,region,inputs,built):
    sys.path.insert(0,str(dual))
    from check_dual import command,refusal_tests
    tool=built/"hia"
    k.pinned(tool,k.HIA)
    failures=refusal_tests(tool,k.pinned(built/"self.bundle",k.SELF),
                           k.pinned(source/"cross.bundle",k.TARGETS))
    rows=[json.loads(x) for x in k.pinned(region/"probes.jsonl",k.PROBES).splitlines()]
    fixed=list(records(k.pinned(inputs/"probes.bin",CONTROL)))
    k.check(len(rows)==len(fixed)==97 and len(failures)==23,"control counts")
    counts=Counter()
    ledger=sha256()
    prefix=["qemu-aarch64"] if platform.machine()=="x86_64" else []
    data=bytes((137*i+5)&255 for i in range(97))
    with TemporaryDirectory() as directory:
        f=Path(directory)/"probe"
        for i,(r,s) in enumerate(zip(rows,fixed)):
            k.check(r["case"]==i and r["source"]==k.digest(s),"fixed case")
            image=command(tool,s)
            k.check(k.digest(image)==r["image"],"exact fixed image")
            f.write_bytes(image)
            f.chmod(0o500)
            p=subprocess.run([*prefix,f],input=data,capture_output=True,timeout=10,
                             env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
            f.unlink()
            k.check(p.returncode==r["status"] and not p.stderr and
                    len(p.stdout)==r["size"] and k.digest(p.stdout)==r["stdout"],i)
            counts[r["category"]+("/bounds" if p.returncode else "/ok")]+=1
            if not p.returncode:
                ledger.update(bytes([i])+sha256(p.stdout).digest())
    print(json.dumps(dict(calls=counts,refusals=failures,normal_ledger=ledger.hexdigest()),
                     sort_keys=True,indent=2))


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
