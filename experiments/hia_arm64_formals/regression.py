# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Regression of the native CLI on the fixed source ledger and region probes."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def check(ok,why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path,key):
    data=path.read_bytes()
    check(not path.is_symlink() and digest(data)==key,path)
    return data


def command(tool,raw,status=0):
    p=subprocess.run(["qemu-aarch64",tool],input=raw,capture_output=True,timeout=45,
                     env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    check(p.returncode==status and not p.stderr and bool(p.stdout)==(status==0),
          (tool.name,status,p.returncode,p.stderr[:90]))
    return p.stdout


NEW="df794b047f0be7d62317cc089fb35f05d631e9025fdf7d3c921764edf1929217"


def main(root,dual,region,hia):
    pinned(hia,NEW)
    sys.path.insert(0,str(region))
    from exercises import examples
    rows=pinned(region/"result.jsonl","bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    counts=Counter()
    receipts=sha256()
    for line in rows.splitlines():
        r=json.loads(line)
        group=r["group"]
        check(group in ("tree","dual/src","dual/targets"),group)
        folder=root if group=="tree" else dual/group.split("/")[1]
        raw=pinned(folder/r["path"],r["source"])
        result=command(hia,raw,2 if r["new"] else 0)
        if result:
            check(digest(result)==r["image"],r["path"])
        counts[group+("_match" if result else "_no_output")]+=1
        receipts.update(bytes.fromhex(r["source"])+bytes.fromhex(digest(result)))
    check(sum(counts.values())==604,counts)
    log=pinned(region/"probes.jsonl","6428557a4d9c7e2ceee9a597b9b3aaa7480831fbaccebfb3bbcd0fecc42ca460")
    for line,(_,raw,_) in zip(log.splitlines(),examples(),strict=True):
        r=json.loads(line)
        check(digest(raw)==r["source"] and digest(command(hia,raw))==r["image"],r["case"])
        counts["probe_match"]+=1
        receipts.update(bytes.fromhex(r["source"])+bytes.fromhex(r["image"]))
    print(json.dumps(dict(compiler=NEW,counts=counts,ordered_pairs=receipts.hexdigest()),
                     indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
