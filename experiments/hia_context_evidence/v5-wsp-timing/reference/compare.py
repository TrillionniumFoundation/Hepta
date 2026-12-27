"""Repeat exact WSP program, rule and linked x86-64 comparisons without loading the images."""
import sys
from pathlib import Path
import json
import subprocess as sp

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(Path(sys.argv[3]).resolve()),str(Path(sys.argv[4]).resolve())]
from gates import sha,assemble,cases
from semantics import bv,machine
import z3 as z
import cvc5


def spec(name,x):
    def finite(word):
        return z.Extract(62,52,word)!=2047
    def negative(word):
        return z.Extract(63,63,word)==1
    def nonnegative(word):
        return z.Or(z.Not(negative(word)),z.Extract(62,0,word)==0)
    if name=="wsp_clock_select":
        parent,candidate,tick,want=x
        return z.If(z.And(tick==want,z.ULT(tick,bv(7))),candidate,parent)
    if name=="wsp_local_fosd_select":
        a,b,cdf,mean,scope=x
        allow=z.And(z.Or(a==1,a==2,a==3),z.Or(b==0,b==4,b==5),finite(cdf),nonnegative(cdf),
                    finite(mean),nonnegative(mean),z.Extract(62,0,mean)!=0,scope==1)
        return z.If(allow,b,a)
    assert name=="wsp_quality_gate"
    m,r,c,j,minimum,scope=x
    # The public diagnostic mask uses comparisons of binary64 encodings even
    # on nonfinite words. Semantic acceptance of the final mask is separate.
    errors=[z.Or(*[z.Not(finite(q)) for q in x[:5]]),
            z.Not(nonnegative(m)),z.Not(nonnegative(r)),z.Not(nonnegative(c)),
            z.Or(negative(j),z.ULE(j,minimum)),negative(minimum),scope!=2]
    result=bv(0)
    for k,cond in enumerate(errors):
        result=result|z.If(cond,bv(1<<k),bv(0))
    return result


def core(fn,x):
    # Interpret only the finite primitive vocabulary of these three kernels.
    d={a["name"]:b for a,b in zip(fn["params"],x,strict=True)}
    block,=fn["blocks"]
    assert fn["params"]==block["params"] and all(q["type"]=="u64" for q in fn["params"])
    dispatch={"bit.and":lambda a,b:a&b,"bit.or":lambda a,b:a|b,"select":z.If,"bool.or":z.Or,
              "bool.and":z.And,"compare.eq":lambda a,b:a==b,"compare.lt":z.ULT,
              "compare.le":z.ULE,"compare.gt":z.UGT,"compare.ge":z.UGE}
    for r in block["ops"]:
        out,=r["out"]
        op=r["op"]
        v=bv(r["attrs"]["value"]) if op=="const" else dispatch[op](*[d[k] for k in r["args"]])
        assert out["name"] not in d and ((z.is_bv(v) and out["type"]=="u64") or
                                         (z.is_bool(v) and out["type"]=="bool"))
        d[out["name"]]=v
    out,=block["term"]["values"]
    assert block["term"]["op"]=="ret"
    return d[out]


def query(predicate,expect):
    solver=z.SolverFor("QF_BV")
    solver.set(timeout=30000)
    solver.add(predicate)
    smt="(set-logic QF_BV)\n"+solver.sexpr()+"\n(check-sat)\n"
    zans=str(solver.check())
    other=cvc5.Solver()
    other.setOption("tlimit-per","30000")
    parser=cvc5.InputParser(other)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,smt,"wsp-gate")
    ans=[]
    while True:
        cmd=parser.nextCommand()
        if cmd.isNull():break
        val=cmd.invoke(other,parser.getSymbolManager()).strip()
        if val:ans.append(val)
    assert ans==[expect] and zans==expect,(ans,zans,expect)
    return dict(sha256=sha(smt.encode()),result=expect)


def verify(path,rows):
    outputs={}
    for mode in ("baseline","stack","placed"):
        f,plan,obj,linked,dis,r=assemble(path,mode)
        name=f["name"]
        x=[z.BitVec("arg_"+str(i),64) for i in range(len(f["params"]))]
        summary=dict(elf=sha(linked),object=sha(obj),sidecar=sha(plan),core=r["mapping"]["core_sha256"],
                     text=r["mapping"]["machine_text_bytes"],placements=r["machine_plan"]["value_registers"][name])
        outputs[mode]=summary
        if mode=="baseline":
            target=spec(name,x)
            reference=core(f,x)
            proofs=dict(core_rule=query(reference!=target,"unsat"),
                        zero=query(target==0,"sat"),nonzero=query(target!=0,"sat"))
            for row in rows:
                assert row["function"]==name and row["expected"]["status"]=="returned"
                v=z.simplify(z.substitute(target,*zip(x,map(bv,row["arguments"]),strict=True)))
                assert [v.as_long()]==row["expected"]["values"]
            continue
        result,geometry=machine(linked,name,x,dis)
        assert geometry["text"]==summary["text"]
        summary["geometry"]=geometry
        # Keep the bit-vector input variables identical in both comparisons.
        proofs[mode+"_rule"]=query(result!=target,"unsat")
        proofs[mode+"_core"]=query(result!=reference,"unsat")
        if mode=="stack":
            preceding=result
        else:
            proofs["plan_equivalence"]=query(result!=preceding,"unsat")
    return dict(name=name,workload=len(rows),outputs=outputs,proofs=proofs)

if __name__=="__main__":
    gates=[verify(path,rows) for path,rows in cases()]
    print(json.dumps(dict(gates=gates,solvers=[z.get_version_string(),cvc5.__version__],
                          linker=sp.check_output(["/usr/bin/ld","--version"],text=True).splitlines()[0],
                          target_executed=False),sort_keys=True,indent=2))
