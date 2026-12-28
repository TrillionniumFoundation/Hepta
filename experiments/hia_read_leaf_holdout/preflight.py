"""Select inputs without invoking or timing a candidate native counter."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corpus
import generated
from corpus import run,trial,require


def select(snap,hepta,runtime):
    generated.install(hepta,snap)
    rows,groups,checks=corpus.select(hepta,runtime)
    by_group={}
    for name,cases in groups.items():
        require(len(cases)>0,"empty group")
        selected=[row for row in rows if row["group"]==name]
        entries=[row for row in selected if row["decision"]=="timed"]
        require(len(entries)==len(cases),"missing provenance")
        sizes=sorted(len(d) for d,_ in cases)
        by_group[name]={"inventory":len(selected),"decisions":dict(Counter(row["decision"] for row in selected)),
                        "origins":dict(Counter(row["repo"]+"/"+row["origin"] for row in entries)),
                        "unique_files":len(cases),"unique_bytes":sum(sizes),"unique_tokens":sum(n for _,n in cases),
                        "min_bytes":sizes[0],"max_bytes":sizes[-1],"input_sha256":run.digest(run.pack(cases))}
    manifest=b"".join(run.json_bytes(row) for row in rows)
    identity={"manifest_sha256":run.digest(manifest),"groups":by_group,
              "checks":len(checks),"checks_sha256":run.digest(run.pack(checks)),
              "prior":{"original_revisions":corpus.ORIGINAL,"additional_revision":corpus.WORKER,
                       "historical_hepta":411,"runtime_hepta":787,"generated":160,
                       "historical_json":975,"control_cases":120562}}
    return manifest,identity,groups,checks


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        tree,_=trial.V.snapshot(Path(work),core_only=True)
        sys.path.insert(0,str(tree))
        manifest,identity,_,_=select(tree,args.hepta.resolve(),args.runtime.resolve())
        print(json.dumps(identity,indent=2,sort_keys=True))
        for name,data in (("inputs.jsonl",manifest),("population.json",run.json_bytes(identity))):
            path=HERE/name
            if args.write:
                with path.open("xb") as stream:
                    stream.write(data)
            else:
                require(path.read_bytes()==data,"different "+name)


if __name__=="__main__":
    main()
