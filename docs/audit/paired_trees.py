# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay four fixed Git trees. No tree code or build script is executed."""
import ast
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys

SNAPSHOTS = [
    ("Hepta","main","809f3523b585a33f2229db941de052cce9b35be8","8ac4010707b78713693f9113081e0cbeb27464ac"),
    ("Hepta","work","91abfa71d5a5046958fc09f796f351652b27d77e","8ec4dc7a0a45d9b54daf1ddd4490ddcd5e617d68"),
    ("hepta-runtime","main","41091c355af0eb91dc3d9eff1bc72ef3944e4ac2","5526e05beab8e8b409feb08510a5965054ccb068"),
    ("hepta-runtime","work","6ff33752e7392618563e74a912df353b02ddc3fc","4468a879ef06f44a65cab4d908182bfe10e0c563"),
]


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def inspect(repo, role, commit, tree):
    def git(*args):
        return subprocess.check_output(["git","-C",repo,*args])

    need(git("rev-parse",commit+"^{tree}").decode().strip() == tree, commit)
    listing = git("ls-tree","-rz",tree).split(b"\0")
    need(not listing.pop(), tree)
    ledger = sha256()
    bytes_read = 0
    ext, modes, hia, paths, by_dir, py, rust = (Counter() for _ in range(7))
    failed, inputs, tracked = [], {}, {}
    with subprocess.Popen(["git","-C",repo,"cat-file","--batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        for entry in listing:
            meta, name = entry.split(b"\t",1)
            mode, kind, oid = meta.split()
            path = name.decode()
            need(mode in (b"100644",b"100755") and kind == b"blob",path)
            proc.stdin.write(oid+b"\n")
            proc.stdin.flush()
            header = proc.stdout.readline().rstrip().split()
            need(header[:2] == [oid,kind],path)
            size = int(header[2])
            data = proc.stdout.read(size)
            need(len(data) == size and proc.stdout.read(1) == b"\n",path)
            need(sha1(b"blob %d\0"%size+data).hexdigest().encode() == oid,path)
            digest = sha256(data).hexdigest()
            row = [path,mode.decode(),size,digest]
            ledger.update(json.dumps(row,separators=(",",":"),ensure_ascii=True).encode()+b"\n")
            tracked[path] = row[1:]
            suffix, top = Path(path).suffix, path.partition("/")[0]
            modes[mode.decode()] += 1
            bytes_read += size
            ext[suffix or "(none)"] += 1
            if suffix == ".py":
                try:
                    ast.parse(data, filename=path)
                except (SyntaxError,ValueError) as e:
                    failed.append([path, type(e).__name__])
                else:
                    py[top] += 1
            if suffix == ".rs":
                rust[top] += 1
            if suffix != ".hepta":
                continue
            inputs[path] = digest
            by_dir[top] += 1
            trimmed = data.lstrip()
            key = next((tag.decode() for tag in (b"hia-asm.v1",b"hia-asm.v2")
                        if trimmed.startswith(tag+b" ")),None)
            if not key:
                key = "JSON-like" if trimmed.startswith(b"{") else "other"
            hia[key] += 1
            paths[key] += size
        proc.stdin.close()
        need(proc.wait()==0,tree)
    report = dict(commit=commit,tree=tree,role=role,files=len(tracked),bytes=bytes_read,
                  modes=modes,extensions=ext,distinct_content=len({row[-1] for row in tracked.values()}),
                  path_mode_size_sha256_jsonl=ledger.hexdigest(),hia_files=len(inputs),
                  hia_by_top=by_dir,hia_leading_form=hia,hia_bytes=paths,
                  hia_distinct=len(set(inputs.values())),python_ast_by_top=py,
                  python_parse_failures=failed,rust_by_top=rust)
    return report, tracked, inputs


def compare(a,b):
    return dict(only_main=len(a.keys()-b.keys()),only_work=len(b.keys()-a.keys()),
                changed=sum(a[k]!=b[k] for k in a.keys()&b.keys()),
                identical=sum(a[k]==b[k] for k in a.keys()&b.keys()))


def main(hepta,runtime):
    results, base = {}, {}
    for name, role, commit, tree in SNAPSHOTS:
        report, files, hia = inspect(hepta if name=="Hepta" else runtime, role, commit, tree)
        print(name,role,len(files),len(hia),file=sys.stderr)
        results.setdefault(name,{})[role] = report
        if role=="main":
            base[name] = (files,hia)
        else:
            left, code = base.pop(name)
            results[name]["delta"] = dict(files=compare(left,files),hia=compare(code,hia))
    print(json.dumps(results,sort_keys=True,indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:])
