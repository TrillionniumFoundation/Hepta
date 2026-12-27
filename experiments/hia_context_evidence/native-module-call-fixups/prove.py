"""Small symbolic obligations for the verified controller, never the research objects."""
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from material import need,pretty,setup
import invoke

CORE="d819f504e03a4517e0fc1ad66a199731031fce5ffbbb61c4c01cfa15e1f9b557"


def transaction(fn,z):
    n,m=z.BitVecs("object_length text_length",64)
    status=z.BitVec("plan_status",32)
    alloc=z.Bools("scratch_ok object_ok text_ok")
    fits=z.And(z.ULE(n,4194304),z.ULE(m,4194304))
    permitted=z.And(fits,*alloc)
    commit=z.And(permitted,status==0)
    wanted=z.If(fits,z.If(z.And(*alloc),status,z.BitVecVal(27,32)),z.BitVecVal(1,32))
    row={b["id"]:b for b in fn["blocks"]}
    violations=[]
    paths=[]
    def visit(key,args,path,live,views,called,writes,seen):
        need(key not in seen,"gate cycle")
        block=row[key]
        env={p["name"]:v for p,v in zip(block["params"],args,strict=True)}
        def must(v):
            violations.append(z.And(path,z.Not(v)))
        for op in block["ops"]:
            tag,attrs=op["op"],op["attrs"]
            x=[env[k] for k in op["args"]]
            y=[]
            if tag=="buffer.len":
                y=[{"out":n,"linked":m}[x[0]]]
            elif tag=="const":
                y=[z.BitVecVal(attrs["value"],32 if op["out"][0]["type"]=="u32" else 64)]
            elif tag in ("compare.eq","compare.le","bool.and"):
                y=[{"compare.eq":lambda a,b:a==b,"compare.le":z.ULE,"bool.and":z.And}[tag](*x)]
            elif tag=="buffer.try_new":
                i=len(live)
                need(i<3 and not views,"reserve only")
                name=("state","image","payload")[i]
                live[name]=x[0]
                must(z.And(fits,x[0]==(32768,n,m)[i]))
                y=[name,alloc[i]]
            elif tag in ("borrow.read","borrow.mut"):
                need(x[0] in live and x[0] not in views,"private view")
                views[x[0]]=tag
                y=[x[0]]
            elif tag=="call":
                need(attrs=={"function":"plan"} and x==["auth","a","b","state","image","payload"]
                    and views=={k:"borrow.mut" for k in ("state","image","payload")} and
                    not called and not writes,"only internal writable roots")
                called=True
                must(permitted)
                y=[status]
            elif tag=="loan.end":
                del views[x[0]]
            elif tag=="owner.drop":
                need(x[0] not in views,"live loan")
                del live[x[0]]
            elif tag=="buffer.copy_range":
                out,src,d,s,count=x
                need(called and views[src]=="borrow.read" and out in ("out","linked"),"private to external")
                must(z.And(commit,d==0,s==0,count==live[src],count=={"out":n,"linked":m}[out]))
                writes+=((out,src),)
            else:
                raise ValueError(tag)
            env.update((o["name"],v) for o,v in zip(op["out"],y,strict=True))
        term=block["term"]
        if term["op"]=="ret":
            need(not live and not views,"balanced normal path")
            expected=(("out","image"),("linked","payload"))
            must(z.And(env[term["values"][0]]==wanted,permitted==called,
                z.If(commit,z.BoolVal(writes==expected),z.BoolVal(writes==()))))
            paths.append(path)
            return
        need(term["op"] in ("branch","jump"),"gate edge")
        if term["op"]=="jump":
            edges=[(term,z.BoolVal(True))]
        else:
            test=env[term["cond"]]
            edges=[(term["then"],test),(term["else"],z.Not(test))]
        for edge,guard in edges:
            visit(edge["target"],[env[k] for k in edge["args"]],z.And(path,guard),dict(live),
                  dict(views),called,writes,seen|{key})
    visit(fn["entry"],["auth","a","b","out","linked"],z.BoolVal(True),{},{},False,(),set())
    need(len(paths)==4,"four branches")
    violations.append(z.Not(z.Or(*paths)))
    violations.extend(z.And(g,h) for i,g in enumerate(paths) for h in paths[:i])
    return z.Or(*violations)


def patch(fn,z):
    # Fixed SSA identities for this pinned pair of tail blocks. Consume the
    # recorded target-offset load as an opaque, range-constrained input.
    block={b["id"]:b for b in fn["blocks"]}
    source=block["b25"]
    write=block["b27"]
    size,slot,dest,ident,total=z.BitVecs("size slot destination target total",64)
    local=z.ULT(ident,total)
    truth=z.If(local,dest+4192,dest)
    bounds=z.And(z.ULE(size,4194304),z.UGE(size,5),z.UGT(slot,0),z.ULE(slot,size-4),
       z.UGT(total,0),z.ULE(total,379),z.ULT(ident,total+5),
       z.If(local,z.ULT(dest,size),z.And(z.UGE(dest,4112),z.ULT(dest,4192),dest&15==0)))
    vals={"v743":slot,"v741":ident,"v724":total,"v764":dest,"v722":"mirror"}
    def apply(ins,env):
        op=ins["op"]
        argv=[env[k] for k in ins["args"]]
        if op=="const":
            val=z.BitVecVal(ins["attrs"]["value"],64)
        elif op=="int.cast":
            need(ins["attrs"]=={"mode":"wrap"},"wrap")
            val=z.Extract(7,0,argv[0]) if ins["out"][0]["type"]=="u8" else argv[0]
        else:
            if op=="int.shr.checked":
                need(z.is_bv_value(argv[1]) and argv[1].as_long()<64,"fixed checked shift")
            val={"compare.lt":z.ULT,"compare.gt":z.UGT,"select":z.If,"bool.and":z.And,
               "int.add.wrap":lambda x,y:x+y,"int.sub.wrap":lambda x,y:x-y,"int.shr.checked":z.LShR}[op](*argv)
        env[ins["out"][0]["name"]]=val
    active=False
    for ins in source["ops"]:
        result=ins["out"][0]["name"] if ins["out"] else None
        if active or result=="v754":
            apply(ins,vals)
        if result=="v764":
            need(ins["op"]=="buffer.load.u64.le","target lookup")
            active=True
    term=source["term"]
    need(active and term["op"]=="branch" and term["else"]["target"]=="b27" and term["then"]["target"]=="b26",
         "range branch")
    env={p["name"]:vals[k] for p,k in zip(write["params"],term["else"]["args"],strict=True) if k in vals}
    saved=[]
    for ins in write["ops"]:
        if ins["op"]=="buffer.store":
            buf,at,value=[env[k] for k in ins["args"]]
            need(buf=="mirror","only mirror patched")
            saved.append((at,value))
            if len(saved)==4:
                break
        else:
            apply(ins,env)
    need(len(saved)==4 and sum(ins["op"]=="buffer.store" for ins in write["ops"])==4,"four writes")
    displacement=z.SignExt(32,z.Concat(*[b for _,b in reversed(saved)]))
    valid=z.And(z.Not(vals[term["cond"]]),*[z.And(at==slot+i,z.ULT(at,size)) for i,(at,_) in enumerate(saved)],
                4192+slot+4+displacement==truth)
    return z.And(bounds,z.Not(valid))


def solve(z,cvc5,bad,expected):
    solver=z.SolverFor("QF_BV")
    solver.add(bad)
    code="(set-logic QF_BV)\n"+solver.sexpr()+"(check-sat)\n"
    need(str(solver.check())==expected,"Z3")
    engine=cvc5.Solver()
    parser=cvc5.InputParser(engine)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,code,"fixups.smt2")
    lines=[]
    while not parser.done():
        cmd=parser.nextCommand()
        if cmd.isNull():
            break
        result=cmd.invoke(engine,parser.getSymbolManager()).strip()
        if result:
            lines.append(result)
    need(lines==[expected],"cvc5")
    return dict(z3=expected,cvc5=expected,smt2=code)


def run():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--solver-dir",type=Path,action="append",default=[])
    chosen,remaining=p.parse_known_args()
    sys.argv[1:]=remaining
    args,c,*_=setup()
    program,_=invoke.build()
    need(program.sha256==CORE,"gate program")
    sys.path.extend(str(path.resolve(strict=True)) for path in chosen.solver_dir)
    import z3,cvc5
    from hepta.hia_program import verify_program
    results={}
    for label,fn,model,field,replacement in (
            ("normal_returns","reassemble",transaction,None,0),("slot","relocate",patch,None,0),
            ("publish_on_error","reassemble",transaction,"zero",1),
            ("shift_high_byte","relocate",patch,"v853",16)):
        doc=program.as_dict()
        body,=[f for f in doc["functions"] if f["name"]==fn]
        if field:
            op,=[op for b in body["blocks"] for op in b["ops"] if op["op"]=="const" and op["out"][0]["name"]==field]
            op["attrs"]["value"]=replacement
        typed=verify_program(doc)
        need((typed.sha256==CORE)==(field is None),"typed body")
        results[label]=dict(solve(z3,cvc5,model(body,z3),"sat" if field else "unsat"),core=typed.sha256)
    c.parent.checkout(c.h)
    return dict(queries=results,normal_returns_only=True,assume_correct_prior_layout=True,all_steps_proved=False,
                z3=z3.get_version_string(),cvc5=cvc5.__version__,research_object_run=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run()))
