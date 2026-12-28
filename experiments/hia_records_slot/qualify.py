"""Bind the isolated compiler export and compare complete cold and controller results."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import FunctionType


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
CHANGES={
    "tools/generate_hia_selfhost.py":"2f8dfd202aef3af693542fe6f1baba19f952d728083227a05078b2237331c303",
    "tools/hia_selfhost_word_memory.py":"6fc849ae6f071903ce7fbce2ccf19f63e8e90591beaeb9871359616cd2303d1a",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json":"4842dff6a35336c0e31ef141dab837bc779f5770707d6d3f16f26840de8ecc59",
    "examples/hia_bootstrap/selfhost.hepta":"3681b69c4bcb4cfbf6d3d43d621cf80ff9ce3f5aaa23fbeb2a6f832694122191",
}
PRIOR={
    "repeat.py":"4ab06adc2b184b6a1a4516d88860ba2d7fceffa2dd567727f9969a7ce7db0930",
    "qualification.py":"c00602a3007942078e09f18f95606861633dd4f671dd70656a12cdd580813f37",
    "measure_borrow.py":"876af0581be6c699dff4aba53826e82bd71faf54668d9212f308243d2c1d99e7",
}
SEED="763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"


def pin(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(path.name)
    return raw


def audit(root,stock,borrow,seed,output):
    for name,expected in PRIOR.items():
        pin(borrow/name,expected)
    r=runpy.run_path(str(borrow/"repeat.py"))
    q,need,digest=r["Q"],r["require"],r["digest"]
    cold=r["cold"]
    report=FunctionType(cold.__code__,dict(cold.__globals__,CHANGES=CHANGES))(root)
    flat=report["generations"][-1]
    modified=report["modified_generations"]
    need(report["generations"]==[flat]*3 and modified[0]!=modified[1]==modified[2]!=flat,"bootstrap convergence")
    pin(seed,SEED)
    source=pin(root/"isolated/examples/hia_bootstrap/selfhost.hepta",CHANGES["examples/hia_bootstrap/selfhost.hepta"])
    command=source.replace(b" selfhost\n",b" selfhost_exec\n",1)
    need(command!=source,"CLI source")
    chain=[]
    prior=seed
    for i in (1,2,3):
        observed=subprocess.run([prior],input=command,capture_output=True,timeout=30,
                                cwd=root,env={"PATH":"","LANG":"C"},check=True)
        need(not observed.stderr and observed.stdout,"compilation")
        prior=root/("cmd"+str(i))
        pin(prior,digest(observed.stdout))
        chain.append(dict(sha256=digest(observed.stdout),bytes=len(observed.stdout)))
    need(chain[0]!=chain[1]==chain[2] and chain[-1]["sha256"]==M["DRIVER"],"CLI convergence")
    left,base=q["controller"](stock,q["STOCK"])
    right,trial=q["controller"](root/"stdio",flat)
    need(left==right and len(set(x["case"] for x in left))==681 and base["pending"]==trial["pending"],
         "controller records")
    compared={}
    for kind in ("input","output"):
        items=[]
        dirs=(stock/"cases",root/"stdio/cases")
        names=[sorted(str(path.relative_to(d)) for path in d.rglob("*."+kind+".bin")) for d in dirs]
        need(names[0]==names[1] and len(names[0])==1206,"case inventory")
        for name in names[0]:
            a,b=((d/name).read_bytes() for d in dirs)
            need(a==b,"filter bytes")
            items.append((name,digest(a)))
        compared[kind]=dict(pairs=len(items),inventory_sha256=digest(json.dumps(items).encode()))
    result=dict(schema="hia.workspace.slots-qualification.v1",head=r["BASE"],tree=r["TREE"],changes=CHANGES,
                prior=PRIOR,code=digest(Path(__file__).read_bytes()),authoring=M["sources"](),seed=SEED,
                cold=report,cli=chain,stock=base,candidate=trial,counts=Counter(x["role"] for x in left),
                compared=compared)
    with output.open("x") as fp:
        fp.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(digest(output.read_bytes()),report["checks"],compared,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","stock","borrow","seed","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    audit(**vars(parser.parse_args()))
