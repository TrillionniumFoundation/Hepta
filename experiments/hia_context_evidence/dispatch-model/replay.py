"""Recompute the finite graph, optionally check a local source pin and run both QF_LIA solvers."""
import argparse
from collections import Counter, deque
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
M=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"model.py")).items() if not k.startswith("_")})
require=M.require
SOURCES={
    "src/mcp/hia_provider.rs":"8e238b3f867e2204188b34f3269ad95dba5ea14d6bb3302275dad649e4a92e2c",
    "src/mcp/server.rs":"f897e814f5c760a9683b1fbd38568eaf453f6512a7b36f432243d38af469a14c",
    "src/mcp/hia_provider_tests.rs":"92fe75d5f56e801e2f5d9722b9b4727ef3c63226329d71e9462d935568251d0d",
    "Cargo.lock":"d3cda2ac15280c6c5dc864dee1a2eb8481ccbca790d71c54d7ed698c12e79050",
}


def local_source(repo):
    env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_OPTIONAL_LOCKS="0",GIT_ALLOW_PROTOCOL="")
    for path,digest in SOURCES.items():
        src=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),
                                    "cat-file","blob",M.VERSION+":"+path],env=env)
        require(sha256(src).hexdigest()==digest,"source bytes differ")
    print("four Runtime blobs match the recorded reference")


def tagged(edges):
    # Explore a single request with a sticky history bit independent of the
    # phase name. Ignore resource guards, even when they would block a step.
    todo=deque([("W",False,False)])
    seen=set(todo)
    while todo:
        src,cancelled,admitted=todo.popleft()
        for e in edges:
            if e.src!=src:
                continue
            stopped=cancelled or e.label.startswith("cancel_")
            entering=e.dst in M.ACTIVE and src not in M.ACTIVE
            if entering and (admitted or stopped or e.label!="check_admit"):
                return False
            if admitted and e.dst not in M.ACTIVE and e.dst!="F":
                return False
            if e.dst not in ("E","F") and e.dst.endswith("c")!=stopped:
                return False
            post=(e.dst,stopped,admitted or entering)
            if post not in seen:
                seen.add(post)
                todo.append(post)
    return True


def controls(summary):
    require(tagged(M.NORMAL),"admission history")
    require(not tagged((*M.NORMAL,M.MUTANTS["miss_recheck"])),"stale-token control")
    # Concrete named callers, keeping their local phase, for every stored
    # witness. Resource changes and active intervals are checked at each step.
    finite=summary["finite"]
    rules={e.label:e for e in (*M.NORMAL,*M.MUTANTS.values())}
    def replay(labels):
        phase=["W"]*finite["callers"]
        free=finite["capacity"]
        live=0
        for name in labels:
            edge=rules[name]
            owner=phase.index(edge.src)
            if edge.available:
                require(free>0,"no unit available")
            phase[owner]=edge.dst
            live+=edge.dl
            free+=edge.df
            require(sum(p in M.ACTIVE for p in phase)==live,"live count mismatch")
            require(min(live,free)>=0,"negative resources")
        return phase,free,live
    require(replay(finite["full_witness"])[-1]==4,"bound not reached")
    late,_,_=replay(finite["late_cancellation_then_body_witness"])
    require("Bc" in late,"late cancellation witness")
    for name,info in summary["counterexamples"].items():
        require(set(info["steps"]) & set(M.MUTANTS)=={name},"mixed mutants")
        phases,free,live=replay(info["steps"])
        require(dict(Counter(phases))==info["phases"] and free==info["free"] and live==info["live"],
                "witness mismatch")
        if name=="early_release":
            require(sum(p in ("B","Bc","E") for p in phases)>4,"body overlap")
        elif name=="miss_recheck":
            require(info["bad"]==1 and "Ac" in phases,"missing stale admission")
        else:
            require(free+sum(p in M.CHARGED for p in phases)!=4,"accounting control")


def solve(z3,cvc5_dir):
    if cvc5_dir is not None:
        sys.path.insert(0,str(cvc5_dir.resolve(strict=True)))
    import cvc5
    script,queries=M.smt()
    zvers=subprocess.check_output([z3,"-version"],text=True).split()[2]
    answers=subprocess.run([z3,"-in","-smt2"],input=script,capture_output=True,
                           text=True,timeout=60,check=True)
    require(not answers.stderr,"z3 diagnostic")
    z=answers.stdout.split()
    solver=cvc5.Solver()
    solver.setOption("incremental","true")
    parser=cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,script,"dispatch")
    c=[]
    while not parser.done():
        cmd=parser.nextCommand()
        if cmd.isNull():
            break
        result=cmd.invoke(solver,parser.getSymbolManager()).strip()
        if cmd.getCommandName()=="check-sat":
            c.append(result)
        else:
            require(not result,"cvc5 diagnostic")
    expected=[expected for _,expected in queries]
    require(len(queries)==96 and set(expected)=={"sat","unsat"} and z==c==expected,
            "missing, unexpected or unknown solver answer")
    return {"schema":"hia.dispatch-obligations.v1","runtime_reference":M.VERSION,
            "smt_sha256":sha256(script.encode()).hexdigest(),
            "checks":len(queries),"answers":dict(Counter(z)),"answers_match_in_order":True,
            "normal_preservation_unsat":sum(status=="unsat" and label.startswith("break_")
                                             for label,status in queries),
            "z3_version":zvers,"cvc5_version":cvc5.__version__,"implementation_verified":False}


def main(args):
    built=M.build()
    for name,content in built.items():
        require((HERE/name).read_bytes()==content.encode(),"model, graph or SMT changed")
    controls(json.loads(built["model.json"]))
    print("finite graph, tagged cancellation histories and named witnesses checked")
    if args.repo is not None:
        local_source(args.repo)
    if args.solve:
        result=solve(args.z3,args.cvc5_dir)
        if args.write:
            (HERE/"solvers.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
        else:
            archived=json.loads((HERE/"solvers.json").read_bytes())
            for key in ("z3_version","cvc5_version"):
                archived[key]=result[key]
            require(archived==result,"solver summary differs")
        print(json.dumps(result,sort_keys=True))
    else:
        print("solver checks skipped, use --solve to run them")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,help="local git repository retaining the pinned Runtime blobs")
    parser.add_argument("--solve",action="store_true")
    parser.add_argument("--z3",default="z3",help="trusted local z3 executable")
    parser.add_argument("--cvc5-dir",type=Path,help="trusted parent directory of the cvc5 Python package")
    parser.add_argument("--write",action="store_true",help="write solvers.json with --solve")
    main(parser.parse_args())
