# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare both unmodified HIA toolchains on the 113 deferred originals."""
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def check(ok,why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def invoke(command,packet):
    p=subprocess.run(command,input=packet,capture_output=True,timeout=30,
                     env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
    check(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),
          (command,packet[:30],p.returncode,p.stderr[:80]))
    return p.returncode,p.stdout


A="7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3"
X="0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60"
LEDGER="bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12"


def test(root,ledger,x,a):
    check(platform.system()=="Linux" and platform.machine()=="x86_64","host")
    check(sha(x.read_bytes())==X and sha(a.read_bytes())==A,"tools")
    check(sha(ledger.read_bytes())==LEDGER,"ledger")
    commands=([x],["qemu-aarch64",a])
    def compare(packet):
        xs,arm=(invoke(c,packet) for c in commands)
        check(xs[1]==arm[1] and (xs[0]==0)==(arm[0]==0),("cross-host mismatch",packet[:40],xs[0],arm[0]))
        return arm[1],(xs[0],arm[0])
    matrix=json.loads(invoke(commands[0],b"targets\n")[1])["profiles"]
    check(matrix==json.loads(invoke(commands[1],b"targets\n")[1])["profiles"],"profiles")
    profiles=("flow","buffer","mutable","rollback")
    targets=matrix["flow"]
    check(len(targets)==len(set(targets))==6 and all(matrix[p]==targets for p in profiles),"target list")
    rows=[r for r in map(json.loads,ledger.read_text().splitlines()) if r["new"]==75]
    check(len(rows)==113,"deferred")
    def one(r):
        raw=(root/r["path"]).read_bytes()
        check(sha(raw)==r["source"],"input")
        accepted={}
        statuses=Counter()
        for kind in profiles:
            results={}
            for target in targets:
                data,codes=compare(f"{kind} {target}\n".encode()+raw)
                statuses[codes]+=1
                if not data:
                    continue
                if "apple" in target:
                    check(data[:8]==bytes.fromhex("cffaedfe0c000001") and data[12:16]==b"\1\0\0\0","Mach-O")
                elif "windows" in target:
                    check(data[:2]==b"\x64\x86" and len(data)>20,"COFF")
                else:
                    check(data.startswith(b"\x7fELF\x02\x01") and data[16:18]==b"\1\0"
                          and int.from_bytes(data[18:20],"little")==(62 if target.startswith("x86_64") else 183),"ELF")
                results[target]=[len(data),sha(data)]
            if results:
                accepted[kind]=results
        return dict(path=r["path"],source=r["source"],group=r["observation"],accepted=accepted,exit_pairs=[[x,y,k] for (x,y),k in sorted(statuses.items())])
    counts=Counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(one,rows):
            counts[row["group"],bool(row["accepted"])]+=1
            print(json.dumps(row,sort_keys=True,separators=(",",":")),flush=True)
    print(sorted(counts.items()),file=sys.stderr)


if __name__=="__main__":
    test(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
