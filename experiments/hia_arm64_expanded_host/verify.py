# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recheck the pinned tree and optional cross-source directory."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from census import compare,digest
from host_model import model


def check(value,why):
    if not value:
        raise ValueError(why)


def pinned(path,expected):
    raw=path.read_bytes()
    check(not path.is_symlink() and digest(raw)==expected,path.name)
    return raw


def inputs(root,old,work):
    pinned(old,"eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f")
    source=pinned(work/"cli.hepta","9e39eabb5f7740e95374d9520fd7e0885a8d3d747f8d13eba72b473cda6b2754")
    for i in range(1,4):
        stage=pinned(work/f"stage{i}","5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed")
    product=model(root)
    image,body=product(source)
    check(stage==image,"modeled compiler")
    print("stage",digest(stage),"text",len(body),digest(body))
    return product


def survey(root,old,work,dual=None):
    product=inputs(root,old,work)
    groups={"tree":root}
    ledgers=[HERE/"corpus.jsonl"]
    if dual:
        groups.update({"dual/src":dual/"src","dual/targets":dual/"targets"})
        ledgers.append(HERE/"dual.jsonl")
    for ledger in ledgers:
        state=Counter()
        refused=Counter()
        for line in ledger.read_text().splitlines():
            row=json.loads(line)
            group=row["group"]
            name=row["path"]
            raw=pinned(groups[group]/name,row["source"])
            computed=compare(group,name,raw,old,work/"stage3",product)
            check(computed==row,group+"/"+name)
            state[group,row["old"],row["new"]]+=1
            if row["new"]:
                refused[row["observation"]]+=1
        print(sorted(state.items()),sorted(refused.items()))


if __name__=="__main__":
    survey(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
