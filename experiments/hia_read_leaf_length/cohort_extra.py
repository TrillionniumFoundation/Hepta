"""Generate a separate post-selection cohort from additional pinned source constructors."""
from collections import Counter,defaultdict
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import *
import corpus

TOOLS=("parameter_cases","chain_cases","chain_flow_cases")


def additions(snap,hepta):
    identities={}
    for stem in TOOLS:
        path="tools/hia_selfhost_"+stem+".py"
        text=run.command("git","show",run.REV+":"+path,cwd=hepta)
        (snap/path).write_bytes(text)
        identities[path]=run.digest(text)
    from tools import hia_selfhost_parameter_cases as params
    from tools import hia_selfhost_chain_cases as chains
    from tools import hia_selfhost_chain_flow_cases as flow
    for module in (params,chains,flow):
        path=Path(module.__file__).relative_to(snap).as_posix()
        for case in module.cases():
            b=case["source"].encode() if isinstance(case["source"],str) else case["source"]
            yield dict(path=path,generator_sha256=identities[path],case=case["id"],
                       bytes=len(b),sha256=run.digest(b)),b


def select(snap,hepta,runtime):
    from hepta.hia_agent_assembly import assemble_program
    previous_manifest,pop,groups,checks=old.preflight.select(snap,hepta,runtime)
    require(previous_manifest==(HOLD/"inputs.jsonl").read_bytes() and
            run.json_bytes(pop)==(HOLD/"population.json").read_bytes(),"previous population changed")
    ready=[]
    rows=[]
    wanted=set()
    for row,data in additions(snap,hepta):
        rows.append(row)
        n,pos=T.oracle(data)
        require(pos is None and len(data)<=run.LIMIT,"bad generated text")
        p=assemble_program(data)
        lines=corpus.body(data)
        norm=corpus.normalized(lines)
        row.update(tokens=n,abstract=corpus.abstract(lines),core=p.sha256)
        wanted.update(corpus.windows(norm))
        ready.append((row,data,norm))
    need=defaultdict(set)
    for w in wanted:
        need[w[0]].add(len(w))
    def common(lines):
        return {lines[i:i+k] for i,s in enumerate(lines) for k in need.get(s,()) if i+k<=len(lines)}&wanted
    prior=list(map(json.loads,previous_manifest.splitlines()))
    hashes={r["sha256"] for r in prior if "sha256" in r}
    cores={r["core_sha256"] for r in prior if "core_sha256" in r}
    shapes={r["abstract_sha256"] for r in prior if "abstract_sha256" in r}
    for path in (trial.PRIOR/"results/runtime.jsonl",trial.V.OLD/"results/fresh.jsonl"):
        for r in map(json.loads,path.read_bytes().splitlines()):
            hashes.add(r["sha256"])
            cores.add(r.get("core_sha256") or r.get("admitted_core_sha256"))
    earlier=set()
    lengths={len(lines) for _,_,lines in ready}
    require(min(lengths)>=8,"expected at least eight body lines")
    def known():
        yield from corpus.existing(hepta,runtime)
        for i in range(160):
            yield trial.T.old.fresh.assembly(i,run.REV)
        for _,value in corpus.inputs(hepta,runtime):
            if value:
                yield value
    for b in known():
        raw=corpus.body(b)
        hashes.add(run.digest(b))
        if len(raw) in lengths:
            shapes.add(corpus.abstract(raw))
        earlier.update(common(corpus.normalized(raw)))
    cases=[]
    for row,b,norm in sorted(ready,key=lambda r:(-len(r[2]),r[0]["path"],r[0]["case"])):
        w=corpus.windows(norm)
        row["decision"]="timed"
        if row["sha256"] in hashes or row["core"] in cores:
            row["decision"]="duplicate"
        elif row["abstract"] in shapes:
            row["decision"]="structure"
        elif w&earlier:
            row["decision"]="window"
        else:
            hashes.add(row["sha256"])
            cores.add(row["core"])
            shapes.add(row["abstract"])
            earlier.update(common(norm))
            cases.append((b,row["tokens"]))
    require(cases,"no new generator survived")
    groups["fresh"]=cases
    return rows,groups,checks


if __name__=="__main__":
    import argparse,tempfile
    from common import tree
    p=argparse.ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--runtime",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        snap,_=tree(Path(tmp),core_only=True)
        rows,groups,_=select(snap,args.hepta,args.runtime)
    print(Counter(r["decision"] for r in rows))
    print([(len(b),n) for b,n in groups["fresh"]])
    with (HERE/"additional.jsonl").open("xb") as out:
        for r in rows:
            out.write(run.json_bytes(r))
