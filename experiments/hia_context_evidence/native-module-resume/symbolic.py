"""Local QF_BV proof over the actual acyclic transition dispatcher and checkpoint writer."""
from pathlib import Path
import sys,runpy,json,argparse,graphlib
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
import context
from context import sha,need


def interpretation(fn,z):
    # Control flow comes from Core. Helper results and loaded words are symbolic.
    var={}
    def sym(key):
        if key not in var:
            var[key]=z.BitVec(key,64)
        return var[key]
    def cv(x):
        return z.BitVecVal(x,64)
    def index(x):
        n=z.simplify(x)
        need(z.is_bv_value(n),"fixed access")
        return n.as_long()
    def resize(v,t):
        n={"u32":32,"u8":8,"usize":64,"u64":64}[t]
        return z.Extract(n-1,0,v) if n<v.size() else z.ZeroExt(n-v.size(),v)
    deps=graphlib.TopologicalSorter()
    blocks={b["id"]:b for b in fn["blocks"]}
    for k,b in blocks.items():
        deps.add(k)
        term=b["term"]
        for edge in ([term] if term["op"]=="jump" else [term["then"],term["else"]]
                     if term["op"]=="branch" else []):
            deps.add(edge["target"],k)
    dispatch=fn["name"]=="advance"
    args=(["raw","pad","ticket","old","reply","out","facts","work","a","b"] if dispatch else
          ["ticket","out","facts","work",sym("profile"),sym("phase"),sym("a"),sym("b"),sym("status")])
    pending=defaultdict(list)
    pending[fn["entry"]].append((z.BoolVal(True),args))
    def merge(choices):
        current=choices[0][1]
        for cond,v in choices[1:]:
            if isinstance(v,str):
                need(v==current,"same root")
            elif not v.eq(current):
                current=z.If(cond,v,current)
        return current
    def service(phase):
        return z.If(phase==7,cv(0),z.If(phase==6,cv(3),z.If(phase==4,cv(2),cv(1))))
    calls=[]
    passed=[]
    stored=[]
    copies=[]
    fills=[]
    returns=[]
    for key in deps.static_order():
        b=blocks[key]
        incoming=pending[key]
        need(incoming,"reachable")
        active=z.simplify(z.Or(*[r for r,_ in incoming]))
        env={p["name"]:merge([(test,args[i]) for test,args in incoming]) for i,p in enumerate(b["params"])}
        for op in b["ops"]:
            a=[env[k] for k in op["args"]]
            name=op["op"]
            if name=="const":
                value=cv(op["attrs"]["value"])
            elif name=="buffer.len":
                value=sym("size_"+a[0])
            elif name=="buffer.load.u64.le":
                value=sym(a[0]+"_"+str(index(a[1])))
            elif name=="int.cast":
                need(op["attrs"]=={"mode":"wrap"},"modular cast")
                value=resize(a[0],op["out"][0]["type"])
            elif name=="buffer.copy_range":
                copies.append(a)
                continue
            elif name=="buffer.fill_range":
                fills.append(a)
                continue
            elif name=="buffer.store.u64.le":
                need(a[0]=="out","only publication")
                stored.append((index(a[1]),a[2]))
                continue
            elif name=="call":
                callee=op["attrs"]["function"]
                if callee=="same":
                    callee="anchor" if a[0]=="ticket" else "source"
                calls.append((active,callee))
                if callee=="publish":
                    need(a[:4]==["ticket","out","facts","work"],"publication roots")
                    passed.append((active,a[5]))
                    value=service(a[5])
                else:
                    need("out" not in [v for v in a if type(v) is str],"scratch isolation")
                    value=resize(sym("call_"+callee),op["out"][0]["type"])
            else:
                value={"compare.lt":z.ULT,"compare.eq":lambda x,y:x==y,"compare.ne":lambda x,y:x!=y,
                       "compare.le":z.ULE,"compare.ge":z.UGE,"compare.gt":z.UGT,"bool.and":z.And,"bool.or":z.Or,
                       "select":z.If,"int.add.wrap":lambda x,y:x+y,"int.mul.wrap":lambda x,y:x*y}[name](*a)
            out,=op["out"]
            env[out["name"]]=value
        def edge(e,guard):
            pending[e["target"]].append((guard,[env[k] for k in e["args"]]))
        term=b["term"]
        if term["op"]=="ret":
            v,=term["values"]
            returns.append((active,env[v]))
        elif term["op"]=="jump":
            edge(term,active)
        else:
            need(term["op"]=="branch","fixed control flow")
            edge(term["then"],z.And(active,env[term["cond"]]))
            edge(term["else"],z.And(active,z.Not(env[term["cond"]])))
    if not dispatch:
        need(len(fills)==1 and fills[0][0]=="out" and [index(x) for x in fills[0][1:]]==[0,262400,0],
             "reset before writing")
        need(len(returns)==1 and len(copies)==4 and [k for k,v in stored]==list(range(0,112,8)),"layout")
        phase=sym("phase")
        n,m,seq=sym("facts_0"),sym("facts_8"),sym("ticket_0")
        assumptions=z.And(z.UGE(phase,1),z.ULE(phase,7),z.ULE(m,4096),z.ULE(seq,50))
        size=z.If(z.ULE(phase,2),cv(131072),65536+m*16)
        code=service(phase)
        expected=[cv(3544415819513284936),seq+1,phase,sym("ticket_8"),sym("profile"),n,m,
                  sym("facts_16"),size,sym("a"),sym("b"),sym("status"),code,sym("facts_24")]
        correct=[v==expected[i] for i,(_,v) in enumerate(stored)]
        for row,(root,d,s,count) in zip(copies,[("ticket",128,48,32),("ticket",160,16,32),
                              ("facts",256,0,size),("work",131328,0,131072)],strict=True):
            need(row[:2]==["out",root],"copy roots")
            correct.extend([row[2]==d,row[3]==s,row[4]==count])
        correct.extend([returns[0][1]==code,z.UGE(size,65536),z.ULE(size,131072)])
        return z.And(assumptions,z.Not(z.And(*correct)))
    need(len(passed)==6 and not fills and not stored and [a[:2] for a in copies]==[["facts","old"],["work","old"]],
         "only private workspace before publication")
    seq,old,job=sym("ticket_0"),sym("old_16"),sym("ticket_8")
    consumed=sym("call_consume")
    # Finite helper contracts. Other helper status words are arbitrary.
    assume=z.And(z.Or(consumed==0,consumed==57,consumed==58),
                 z.ULE(sym("call_extract"),0xffffffff),z.ULE(sym("call_finalize"),0xffffffff),
                 z.ULE(sym("call_split"),0xffffffff),z.ULE(sym("call_accept"),0xffffffff))
    def called(name):
        return z.Or(*[g for g,n in calls if n==name])
    def passed_check(name):
        return z.And(called(name),sym("call_"+name)!=0)
    def success(name):
        return z.And(called(name),sym("call_"+name)==0)
    def fresh(service):
        return z.And(sym("ticket_192")==service,sym("ticket_176")==seq,sym("ticket_184")==job)
    step=sym("call_extract")
    zero=z.And(seq==0,old==0,passed_check("empty_state"))
    resume=z.And(z.UGT(seq,0),z.UGE(old,1),z.ULE(old,6),job==sym("old_24"),passed_check("history"),
                 passed_check("source"),sym("old_32")==sym("call_which"))
    trusted=z.And(job!=0,seq==sym("old_8"),z.ULE(seq,50),passed_check("anchor"),passed_check("which"),
                  z.Or(zero,resume))
    checks=[]
    for test,next_phase in passed:
        allowed=z.Or(
            z.And(z.ULE(old,1),called("extract"),passed_check("progression"),
                  z.Or(z.And(next_phase==1,step==101),z.And(next_phase==2,step==100))),
            z.And(old==2,next_phase==3,success("finalize"),passed_check("stable")),
            z.And(old==3,next_phase==4,passed_check("partial"),passed_check("jobs")),
            z.And(old==4,next_phase==5,passed_check("partial"),fresh(2),success("consume")),
            z.And(old==5,next_phase==6,passed_check("binding"),success("split")),
            z.And(old==6,next_phase==7,passed_check("binding"),passed_check("ready"),fresh(3),
                  passed_check("left_page"),passed_check("right_page"),success("accept"),passed_check("issued")))
        checks.append(z.Implies(test,z.And(trusted,allowed)))
    for test,value in returns:
        matching=z.Or(*[z.And(active,value==z.Extract(31,0,service(phase))) for active,phase in passed])
        checks.append(z.Implies(test,z.And(z.ULE(value,3)==matching,(value==0)==
                      z.Or(*[z.And(g,p==7) for g,p in passed]))))
    return z.And(assume,z.Not(z.And(*checks)))


def main():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--solver-dir",action="append",type=Path,default=[])
    p.add_argument("--export")
    settings,rest=p.parse_known_args()
    sys.argv[1:]=rest
    args,c,records=context.init()
    import material
    from hepta.hia_program import verify_program
    solve=runpy.run_path(str(material.HERE/"prove.py"))["solve"]
    ctrl,identity=context.build(records)
    sys.path.extend(str(p.resolve(strict=True)) for p in settings.solver_dir)
    import z3,cvc5
    results={}
    export=None
    for name,field,value in (("advance","v1873",6),("publish","v30",2)):
        for changed in (False,True):
            doc=ctrl.as_dict()
            fn,=[item for item in doc["functions"] if item["name"]==name]
            if changed:
                op,=[op for block in fn["blocks"] for op in block["ops"] if op["out"]
                     and op["out"][0]["name"]==field and op["op"]=="const"]
                op["attrs"]["value"]=value
            approved=verify_program(doc)
            need((approved.sha256==context.PIN)==(not changed),"typed change")
            code=interpretation(fn,z3)
            expected="sat" if changed else "unsat"
            result=solve(z3,cvc5,code,expected)
            query=result.pop("smt2").encode()
            key=name+("_changed" if changed else "")
            results[key]=dict(result,core=approved.sha256,bytes=len(query),smt_sha256=sha(query))
            if key==settings.export:
                export=query
    c.parent.checkout(c.h)
    if settings.export:
        need(export is not None,"known query")
        return export
    return dict(program=identity,queries=results,z3=z3.get_version_string(),cvc5=cvc5.__version__,
                normal_returns=True,assume_helper_contracts=True,full_proof=False,object_invoked=False)


if __name__=="__main__":
    report=main()
    sys.stdout.buffer.write(report if isinstance(report,bytes) else (json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
