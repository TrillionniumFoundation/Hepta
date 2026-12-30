"""Replay the frozen 504 assembly sources. Composite and primitive JSON are outside formatting."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from v2 import bind, migrate, native_pair, frame, need, sha, RELEASE


def read(path,digest):
    b=path.read_bytes()
    need(sha(b)==digest,str(path))
    return b


def inventory(root):
    exp=root/"experiments"
    first=read(exp/"hia_complete_nominal/native-pairs.jsonl",
        "271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681")
    for line in first.splitlines():
        row=json.loads(line)
        yield row["path"],row["v1_sha256"],row["sha256"],row["command"]
    inv=read(exp/"hia_x64_additional/products.json",
        "f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1")
    for row in json.loads(inv)["products"]:
        if row["profile"]=="assembly_v2":
            yield row["path"],row["source_sha256"],row["sha256"],row["command"][1:]
    yield from json.loads(read(HERE/"additional.json","154d144d67746a327910681046f2c4f6b7e4516c019f1a02abcda73ef8787a63"))


def start(root,tool):
    global ROOT,TOOL
    ROOT,TOOL=root,tool
    bind(root,tool)


def examine(row):
    from hepta.hia_agent_assembly import assemble_program
    path,src,expected,cmd=row
    raw=read(ROOT/path,src)
    mode=cmd[0]
    if mode=="exports":
        hdr=frame("exports",cmd[2].split(","),int(cmd[1]))
    elif mode in ("flat","elf","exec-wide","plain"):
        hdr=frame("plain")
    else:
        hdr=frame({"bounded-flat":"bounded","v6-elf":"v6"}[mode])
    try:
        program=assemble_program(raw)
        out,stats=migrate(raw,program)
        result=native_pair(TOOL,hdr,raw,out)
        if not result["matched"] or result["sha256"]!=expected:
            return dict(path=path,failure=result)
        return dict(path=path,core=program.sha256,formatted=sha(out),header=hdr[:4].decode() or "plain",
                    before=len(raw),after=len(out),source=src,output=expected,forms=stats,
                    original=raw[:10].decode())
    except (ValueError,KeyError,RuntimeError) as exc:
        return dict(path=path,failure=str(exc)[:200])


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--hia-self",type=Path,required=True)
    p.add_argument("--jobs",type=int,choices=(1,2,3,4),default=2)
    p.add_argument("--ledger",type=Path)
    a=p.parse_args()
    rows=sorted(inventory(a.root),key=lambda row:row[0])
    need(len(rows)==len({r[0] for r in rows})==504,"frozen inventory differs")
    records=[]
    with ProcessPoolExecutor(max_workers=a.jobs,initializer=start,
                             initargs=(a.root.resolve(),a.hia_self.resolve())) as pool:
        for i,record in enumerate(pool.map(examine,rows),1):
            records.append(record)
            if i%50==0:
                print(i, file=sys.stderr,flush=True)
            if "failure" in record:
                print(json.dumps(record),file=sys.stderr,flush=True)
    raw=b"".join((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode() for r in records)
    if a.ledger:
        with a.ledger.open("xb") as f:
            f.write(raw)
    valid=[x for x in records if "failure" not in x]
    report=dict(sources=len(rows),passed=len(valid),binary=RELEASE,ledger=sha(raw),
                native_calls=2*len(valid),execution=False,headers=dict(Counter(x["header"] for x in valid)),
                versions=dict(Counter(x["original"] for x in valid)),
                source_bytes=sum(x["before"] for x in valid),formatted_bytes=sum(x["after"] for x in valid),
                shortcuts=dict(sum((Counter(x["forms"]) for x in valid),Counter())),
                failed=[x for x in records if "failure" in x])
    print(json.dumps(report,sort_keys=True,indent=2))
    if report["failed"]:
        sys.exit(1)


if __name__=="__main__":
    main()
