# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Extend the four initial Git snapshots to two concrete later commits by blob identity."""
import ast
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys

BASE = json.loads((Path(__file__).resolve().parent/"trees.json").read_bytes())
REVISIONS = {
    "Hepta":("c83ea7136ea35aed83147aa7e57603551e82c21c","0b8fdabdf3c7040ee6bda3cd55553844ea4ac796"),
    "hepta-runtime":("32f3d4fc2150720b228a407d10508690cf5b3e4e","65098faf1c48870fd8b0dbb2240ccc2fd952d9ee"),
}


def scan(repo,name):
    def git(*args):
        return subprocess.check_output(["git","-C",repo,*args])

    def tree(key):
        rows = {}
        for line in git("ls-tree","-rz",key).split(b"\0")[:-1]:
            meta,path = line.split(b"\t",1)
            mode,kind,oid = meta.decode().split()
            if kind != "blob" or path.decode() in rows:
                raise ValueError(line)
            rows[path.decode()] = (mode,oid)
        return rows

    def content(key):
        raw = git("cat-file","blob",key)
        if sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() != key:
            raise ValueError(key)
        return raw

    base = BASE[name]["work"]
    commit,revision = REVISIONS[name]
    old,new = tree(base["tree"]),tree(revision)
    if old.keys() - new.keys():
        raise ValueError("removed paths")
    touched = [p for p in sorted(new) if old.get(p) != new[p]]
    size = base["bytes"]
    read = parsed = 0
    inventory = sha256()
    for p in touched:
        if p in old:
            size -= len(content(old[p][1]))
        mode,key = new[p]
        raw = content(key)
        read += len(raw)
        size += len(raw)
        inventory.update(json.dumps([p,mode,key,len(raw),sha256(raw).hexdigest()]).encode()+b"\n")
        if p.endswith(".py"):
            ast.parse(raw,filename=p)
            parsed += 1
    suffixes = {}
    for ext in [".hepta",".hepta.inc",".py",".rs",".lean"]:
        rows = [r[1] for p,r in new.items() if p.endswith(ext)]
        suffixes[ext] = dict(paths=len(rows),distinct=len(set(rows)),touched=sum(p.endswith(ext) for p in touched))
    return dict(base=base["commit"],commit=commit,tree=revision,files=len(new),bytes=size,
                added=len(new)-len(old),changed=[p for p in touched if p in old],distinct_blobs=len({r[1] for r in new.values()}),
                read_paths=len(touched),read_bytes=read,parsed_python=parsed,
                inventory_sha256=inventory.hexdigest(),extensions=suffixes)


if __name__ == "__main__":
    print(json.dumps({k:scan(Path(p),k) for p,k in zip(sys.argv[1:],REVISIONS,strict=True)},sort_keys=True,indent=2))
