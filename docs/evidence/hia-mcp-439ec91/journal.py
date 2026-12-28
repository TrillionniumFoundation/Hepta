"""Pair retained MCP journals with their reports without exposing request bodies."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


PROFILES=("default","extended","typed","arm64","m0-mcp","m0core-mcp","m3-mcp","core-mcp","json-mcp")
FLAGS=("assembly_v2","native_slot_status","native_slot_original_loop")


def validate(ok,label):
    if not ok:
        raise ValueError(label)


def canonical(item):
    return json.dumps(item,sort_keys=True,separators=(",",":"),allow_nan=False)


def match(records,rows,module):
    pending={}
    pairs=Counter()
    peak=0
    direct=[]
    for row in rows:
        lane,_,phase=row["phase"].rpartition("_")
        validate(lane in ("","owner","native_slot_conflict","consumer") and phase in ("intent","response"),"phase")
        if lane=="":
            sequence=row["sequence"]
            validate(type(sequence) is int and sequence>0,"sequence")
            tags={k:row[k] for k in FLAGS if k in row}
            validate(all(v is True for v in tags.values()) and len(tags)<=1,"tag")
            key=(lane,sequence,row["tool"],canonical(row["arguments"]),canonical(tags))
        elif lane=="owner":
            key=(lane,row["tool"])
        elif lane=="consumer":
            key=(lane,canonical(row["request"]))
        else:
            args=row["arguments"] if phase=="intent" else row["protocol"]["request"]["params"]["arguments"]
            key=(lane,canonical(args))
        if phase=="intent":
            validate(key not in pending,"overlap")
            pending[key]=True
            peak=max(peak,len(pending))
        else:
            validate(key in pending,"unpaired response")
            del pending[key]
            pairs[lane or "tool"]+=1
            if lane=="":
                direct.append({k:row[k] for k in ("arguments","tool","elapsed_ns","response")})
            elif lane=="owner":
                validate(row["result"].get("isError") is not True,"owner error")
            elif lane=="consumer":
                validate("response" in row,"consumer response")
            else:
                validate("response" in row["protocol"],"conflict response")
    validate(rows and not pending and 2*sum(pairs.values())==len(rows),"unresolved intent")
    validate(records and canonical(direct[:len(records)])==canonical(records),"primary report")
    validate(not module or len(direct)==len(records),"module coverage")
    return dict(rows=len(rows),pairs=dict(pairs),peak_pending=peak,report_calls=len(records))


def audit(path):
    digest=lambda raw:sha256(raw).hexdigest()
    reports={}
    counts=Counter()
    for label in PROFILES:
        root=path/label
        report=(root/"report.json").read_bytes()
        journal=(root/"calls.jsonl").read_bytes()
        data=json.loads(report)
        validate(data["status"]=="PASS" and journal.endswith(b"\n"),"unfinished")
        rows=[json.loads(line) for line in journal.splitlines()]
        records=data["calls"]
        observe=lambda items:match(records,items,label.endswith("-mcp"))
        result=observe(rows)
        i=next(i for i,row in enumerate(rows) if row["phase"]=="response")
        refused=0
        for changed in (rows[:-1], rows[:i]+[rows[i]]+rows[i:],
                        rows[:i]+[dict(rows[i],sequence=-1)]+rows[i+1:],
                        rows[:i]+[dict(rows[i],arguments={"wrong":True})]+rows[i+1:],
                        rows[:i]+[dict(rows[i],response={"wrong":True})]+rows[i+1:]):
            try:
                observe(changed)
            except ValueError:
                refused+=1
            else:
                raise ValueError("accepted mutation")
        validate(observe(rows)==result and journal==(root/"calls.jsonl").read_bytes()
                 and report==(root/"report.json").read_bytes(),"changed original")
        counts.update(result["pairs"])
        reports[label]=dict(result,mutations_refused=refused,journal_sha256=digest(journal),
                            report_sha256=digest(report))
    return dict(schema="hia.mcp.journal-replay.v1",source_sha256=digest(Path(__file__).read_bytes()),
                reports=reports,totals=dict(counts),pairs=sum(counts.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    print(json.dumps(audit(p.parse_args().directory),sort_keys=True,indent=2))
