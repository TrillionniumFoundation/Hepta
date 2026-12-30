# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Test each distinct registered input and each target against the pinned source-object ledger."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_darwin_wide_core"))
from check import TARGETS


def check(host,kit,cold_dir,fixture,bulk,ledger,journal):
    sys.path[:0] = [str(kit),str(cold_dir)]
    from cold import digest,read,need,SIGNED
    import replay
    lift = SIGNED == "5dcb30b841d7dc8ebfbd1206da4033c9e5ffa2aea98fd21e342568e2bd915c71"
    need(lift or SIGNED == "77133f8e74e44b17813767af6484d6bba796f22a01d547227f100408b434f18f","build")
    read(host,SIGNED)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",host],check=True,timeout=30)
    ref = read(fixture/"expected.bin","7cd412d6c589df415a059e95ff85dca2f4505f17c92e5c0e070229cb489eca0b")
    records = list(map(json.loads,read(ledger,
        "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12").splitlines()))
    hepta = replay.corpus(bulk,replay.BULK)
    runtime = replay.corpus(fixture/"runtime.xz",replay.RUNTIME)
    need(len(records) == len(hepta) == 604,"Hepta inputs")
    sources = [runtime[p] for i,p in enumerate(unpack_from("<796H",ref)) if i not in (237,241)]
    sources.extend(s for r,s in zip(records,hepta) if r["group"] == "tree")
    need(len(sources) == 1364,"records")
    unique = {}
    for i,data in enumerate(sources):
        pos = 1592+212*i
        need(sha256(data).digest() == ref[pos:pos+32],("input",i))
        row = ref[pos+32:pos+212]
        need(unique.setdefault(data,row) == row,"duplicate source disagreement")
    need(len(unique) == 1145,"distinct byte strings")

    def output(data):
        p = subprocess.run([host],input=data,capture_output=True,timeout=90)
        need(not p.stderr and p.returncode in (0,75) and bool(p.stdout) == (p.returncode == 0),
             ("unexpected",digest(data),p.returncode))
        return p.stdout

    def test(data):
        record = unique[data]
        stamp = digest(data)
        direct = data.startswith(b"{")
        lifted = output(b"lift-v1\n"+data) if lift and direct else None
        if lifted is not None:
            need(lifted.startswith(b"hia-asm.v1 "),("lift",stamp))
            core = output(b"to-core\n"+lifted)
        else:
            core = data if direct else output(b"to-core\n"+data)
        if not core:
            return [stamp,"no-core",None,None,[],0]
        rendered = output(b"to-text\n"+core)
        spelling = "refused" if not rendered else "exact" if rendered == data else "canonical"
        if lifted is not None:
            need(lifted == rendered,("text",stamp))
            before,after = json.loads(data),json.loads(core)
            if before["schema"].startswith("hepta.hia.composite."):
                spelling = "lowered"
            elif before == after:
                spelling = "preserved"
            else:
                before["schema"] = "hepta.hia.program.v8"
                need(before == after,("structure",stamp))
                spelling = "promoted"
        statuses,identity = "",[]
        for i,target in enumerate(TARGETS):
            raw = output(b"core-v1 "+target.encode()+b"\n"+core)
            if lifted is not None:
                head = target.encode()+b"\n"
                need(raw and output(head+data) == raw == output(head+lifted),("triple",stamp,target))
            current = sha256(raw).digest()+pack("<I",len(raw))
            identity.append(digest(raw) if raw else None)
            statuses += "-" if not raw else "=" if current == record[i*36:(i+1)*36] else "!"
        return [stamp,("json" if direct else "text")+"/"+spelling+"/"+statuses,
                digest(core),digest(rendered) if rendered else None,identity,len(core)]

    choices = list(unique)
    rows = {}
    with journal.open("x") as f, ThreadPoolExecutor(3) as pool:
        for j,result in enumerate(pool.map(test,choices)):
            if j % 50 == 0:
                print("distinct",j,file=sys.stderr,flush=True)
            key = result[0]
            print(json.dumps(result,separators=(",",":")),file=f,flush=True)
            rows[key] = result
    stats = summary(host,rows,sources,digest)
    if lift:
        need(stats["inputs"]["matched"] == 6820,"five target coverage")
    print(json.dumps(stats,indent=2,sort_keys=True))


def summary(host,rows,sources,digest):
    ordered = [rows[digest(x)] for x in sources]
    def count(items):
        return dict(total=len(items),over_1_mib=sum(item[5] > 1048576 for item in items),
                    categories=dict(Counter(item[1] for item in items)),
                    matched=sum(item[1].count("=") for item in items),
                    different=sum(item[1].count("!") for item in items))
    return dict(signed=digest(host.read_bytes()),targets=TARGETS,
                distinct=count(list(rows.values())),runtime=count(ordered[:794]),
                hepta=count(ordered[794:]),inputs=count(ordered),
                receipt=digest(json.dumps(ordered,separators=(",",":")).encode()),
                application_executions=0)


if __name__ == "__main__":
    check(*(Path(s).absolute() for s in sys.argv[1:]))
