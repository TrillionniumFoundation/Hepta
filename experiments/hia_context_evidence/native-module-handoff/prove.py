"""Symbolic handoff order, argument provenance, extents and copied interval."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent


def need(ok,why):
    if not ok:
        raise ValueError(why)


def symbolic(fn,z):
    n,m,w,k=z.BitVecs("output_size proof_size prepared_length byte_index",64)
    a,b=z.BitVecs("prepare_status approval_status",32)
    zero=z.BitVecVal(0,64)
    extent=z.And(n==16384,m==8208)
    good_width=z.And(z.UGT(w,0),z.ULE(w,16376))
    prepare=extent
    accept=z.And(prepare,a==0,good_width)
    desired=z.If(extent,z.If(a!=0,a,z.If(good_width,b,z.BitVecVal(35,32))),z.BitVecVal(20,32))
    blocks={block["id"]:block for block in fn["blocks"]}
    leaves=[]
    bad=[]
    def visit(block,args,path,events,live,copy,seen):
        need(block not in seen,"cycle")
        row=blocks[block]
        env={p["name"]:v for p,v in zip(row["params"],args,strict=True)}
        def claim(condition):
            bad.append(z.And(path,z.Not(condition)))
        for ins in row["ops"]:
            op,attrs,out=ins["op"],ins["attrs"],ins["out"]
            x=[env[v] for v in ins["args"]]
            if op=="buffer.len":
                result={"out":n,"proof":m}[x[0]]
            elif op=="const":
                result=z.BitVecVal(attrs["value"],{"u64":64,"usize":64,"u32":32}[out[0]["type"]])
            elif op in ("compare.eq","compare.gt","compare.le","bool.and"):
                result={"compare.eq":lambda l,r:l==r,"compare.gt":z.UGT,"compare.le":z.ULE,"bool.and":z.And}[op](*x)
            elif op=="buffer.new":
                result=out[0]["name"]
                need(result in {"payload","work","exact"} and result not in live,"fresh private allocation")
                live[result]=x[0]
            elif op in ("borrow.read","borrow.mut","loan.end"):
                need(x[0] in live,"private borrow")
                result=x[0]
            elif op=="owner.drop":
                del live[x[0]]
            elif op=="buffer.load.u64.le":
                need(x[0]=="payload" and x[0] in live and events==("A",),"fresh header")
                claim(z.And(x[1]==zero,a==0,live["payload"]==16384))
                result=w
            elif op=="int.cast":
                need(attrs=={"mode":"wrap"} and x[0].size()==64 and out[0]["type"]=="usize","LP64")
                result=x[0]
            elif op=="buffer.copy_range":
                need(copy is None and events==("A",) and x[:2]==["exact","payload"],"unique private copy")
                dest,src,count=x[2:]
                claim(z.And(dest==0,src==8,count==w,live["exact"]==w,live["payload"]==16384,
                      z.UGT(w,0),z.ULE(w,16376),z.ULE(src+count,live["payload"]),
                      z.Implies(z.ULT(k,w),z.And(dest+k==k,src+k==8+k,z.ULT(src+k,live["payload"])))))
                copy=(dest,src,count)
            elif op=="call" and attrs=={"function":"prepare_stage"}:
                need(x==["app","lib","payload","work"] and set(live)=={"payload","work"},"A arguments")
                claim(z.And(prepare,live["payload"]==16384,live["work"]==8208))
                events+=("A",)
                result=a
            elif op=="call" and attrs=={"function":"approve_stage"}:
                need(x==["exact","app","lib","out","proof"] and events==("A",)
                     and copy is not None and set(live)=={"exact"},"B provenance")
                claim(z.And(accept,live["exact"]==w))
                events+=("B",)
                result=b
            else:
                raise ValueError("unmodeled operation")
            if out:
                need(len(out)==1,"SSA")
                env[out[0]["name"]]=result
        term=row["term"]
        if term["op"]=="ret":
            need(not live,"temporary owner on return")
            expected={():z.Not(prepare),("A",):z.And(prepare,z.Not(accept)),("A","B"):accept}
            claim(z.And(expected.get(events,False),env[term["values"][0]]==desired))
            leaves.append(path)
            return
        need(term["op"]=="branch","unmodeled edge")
        for side in ("then","else"):
            target=term[side]
            guard=env[term["cond"]]
            visit(target["target"],[env[key] for key in target["args"]],
                  z.And(path,guard if side=="then" else z.Not(guard)),events,dict(live),copy,seen|{block})
    visit(fn["entry"],["app","lib","out","proof"],z.BoolVal(True),(),{},None,set())
    bad.append(z.Not(z.Or(leaves)))
    bad.extend(z.And(g,h) for i,g in enumerate(leaves) for h in leaves[:i])
    need(len(leaves)==4,"paths")
    return z.Or(bad),(n,m,w,a,b,k)


def query(fn,witness,z,cvc5):
    bad,variables=symbolic(fn,z)
    solver=z.Solver()
    solver.add(bad)
    expected="sat" if witness else "unsat"
    need(str(solver.check())==expected,"Z3")
    if witness:
        solver.add(*[k==v for k,v in zip(variables,witness,strict=True)])
        need(str(solver.check())=="sat","named witness")
    portable=z.Solver()
    portable.add(*solver.assertions())
    script="(set-logic QF_BV)\n"+portable.sexpr()+"(check-sat)\n"
    other=cvc5.Solver()
    parser=cvc5.InputParser(other)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,script,"handoff.smt2")
    result=[]
    while not parser.done():
        command=parser.nextCommand()
        if command.isNull():
            break
        value=command.invoke(other,parser.getSymbolManager()).strip()
        if value:
            result.append(value)
    need(result==[expected],"cvc5")
    return dict(z3=expected,cvc5=expected,witness=witness,smt2=script)


def run():
    replay=runpy.run_path(str(HERE/"reconcile.py"))
    p=replay["parser"]()
    p.add_argument("--checkout",type=Path,required=True)
    p.add_argument("--solver-dir",dest="solvers",type=Path,action="append",default=[])
    args=p.parse_args()
    runner,(proj,_,_,_,identity)=replay["context"]()
    parent=proj.support(args)[3][5]
    h=parent.setup(args)
    from hepta.hia_agent_assembly import assemble_program
    contract=assemble_program((HERE/"handoff.hepta").read_bytes())
    fn=contract.as_dict()["functions"][0]
    need(contract.sha256==proj.CONTRACT and proj.sha(proj.wire(fn))==identity["supervisor"],"owner")
    sys.path.extend(str(path.resolve(strict=True)) for path in args.solvers)
    import z3,cvc5
    outcomes={"handoff":query(fn,None,z3,cvc5)}
    for label,field,value,witness in (
         ("copy_header_not_body","at",0,[16384,8208,1000,0,0,0]),
         ("admit_after_failed_prepare","zero",1,[16384,8208,1000,1,0,0]),
         ("oversized_slice","max",16377,[16384,8208,16377,0,0,0]),
         ("failed_extent_claims_success","extent",0,[16384,8207,0,0,0,0])):
        mutant=deepcopy(fn)
        step,=[op for block in mutant["blocks"] for op in block["ops"]
               if op["op"]=="const" and op["out"][0]["name"]==field]
        step["attrs"]["value"]=value
        outcomes[label]=query(mutant,witness,z3,cvc5)
    parent.checkout(h)
    return dict(queries=outcomes,z3=z3.get_version_string(),cvc5=cvc5.__version__,
                composition=proj.sha(proj.wire(identity)),supervisor=identity["supervisor"],
                normal_returns_only=True,assume_verified_buffer_semantics=True,
                callee_correctness_proved=False,isa_refinement_proved=False)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
