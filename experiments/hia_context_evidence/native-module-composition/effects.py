"""Least simultaneous effect contract for the exact graph; standard QF_BV."""
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compose import SIZES,ENTRY,REFERENCE,analyze
from offline import BASE,load
from model import digest,wire,require

ORDER=["alloc","read","write","trap"]


def mask(effects):
    return sum(1<<ORDER.index(e) for e in effects)


def bv(n):
    return "#x"+format(n,"x")


def statement(k,n):
    return f"(= (bvand {k} {n}) {n})"


def formula(rows,inventory,drop=False):
    names=[r["name"] for r in rows]
    variables={n:"e"+str(i) for i,n in enumerate(names)}
    body={r["name"]:mask(r["direct"]) for r in rows}
    closure={r[0]:mask(r[-1]) for r in inventory}
    sites=[(r["name"],op[2]) for r in rows for op in r["calls"]]
    edges=sorted(set(sites))
    require(all((closure[s]&closure[t])==closure[t] for s,t in edges)
            and all((closure[s]&body[s])==body[s] for s in names),"claimed solution")
    lines=["(set-logic QF_BV)"]
    for node in names:
        v=variables[node]
        lines.append(f"(declare-const {v} (_ BitVec 4))")
        lines.append("(assert "+statement(v,bv(body[node]))+")")
    contrast=("B_4","A_120")
    require(contrast in edges and closure["B_4"]&4,"crossing witness")
    for s,t in edges:
        if drop and (s,t)==contrast:
            continue
        lines.append("(assert "+statement(variables[s],variables[t])+")")
    # Is any bit in our computed closure absent in some simultaneous
    # overapproximation consistent with *all* local and call premises?
    missing=["(not "+statement(variables[n],bv(closure[n]))+")" for n in names]
    lines.append("(assert (or "+" ".join(missing)+"))")
    if drop:
        lines.append("(assert (not "+statement(variables["B_4"],bv(4))+"))")
    lines.append("(check-sat)")
    return ("\n".join(lines)+"\n"),len(edges),sites.count(contrast)


def solve(text,expected,dirs):
    sys.path.extend(str(d.resolve(strict=True)) for d in dirs)
    import z3,cvc5
    sol=z3.SolverFor("QF_BV")
    sol.from_string(text)
    require(str(sol.check())==expected,"Z3 result")
    other=cvc5.Solver()
    parser=cvc5.InputParser(other)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,text,"composition.smt2")
    actual=[]
    while not parser.done():
        cmd=parser.nextCommand()
        if cmd.isNull():
            break
        value=cmd.invoke(other,parser.getSymbolManager()).strip()
        if value:
            actual.append(value)
    require(actual==[expected],"cvc5 result")
    return dict(expected=expected,z3=z3.get_version_string(),cvc5=cvc5.__version__,smt2_sha256=digest(text.encode()))


def run(args):
    raw,pages=load()
    summary,inventory,rows=analyze(raw,pages,SIZES,ENTRY)
    require(inventory==json.loads((BASE/"inventory.json").read_bytes())["inventory"],"inventory")
    cases={}
    for label,drop in [("full",False),("missing_edge",True)]:
        text,distinct,instances=formula(rows,inventory,drop)
        if args.export==label:
            return text
        if not args.export:
            cases[label]=solve(text,"sat" if drop else "unsat",args.solver_dir)
    return json.dumps(dict(whole=REFERENCE,bit_order_low_first=ORDER,distinct_call_pairs=distinct,
               crossing_pair=["B_4","A_120"],omitted_calls_in_control=instances,absent_bit_in_control="write",
               queries=cases,least_effects=summary["effects"],runtime_effect_exactness_proved=False),
               sort_keys=True,indent=2)+"\n"


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--solver-dir",type=Path,action="append",default=[])
    p.add_argument("--export",choices=("full","missing_edge"))
    sys.stdout.write(run(p.parse_args()))
