"""Three local functional obligations on admitted controller Core, all other steps explicit assumptions."""
import sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b
from bridge import need,pretty


def evaluate(z,op,args):
    tag=op["op"]
    if tag=="const":
        return z.BitVecVal(op["attrs"]["value"],64)
    if tag=="int.cast":
        need(op["attrs"]["mode"]=="wrap" and op["out"][0]["type"]=="usize","cast")
        return args[0]
    return {"int.add.wrap":lambda x,y:x+y,"int.mul.wrap":lambda x,y:x*y,
            "int.sub.wrap":lambda x,y:x-y,"compare.lt":z.ULT,"compare.gt":z.UGT,
            "compare.ge":z.UGE,"compare.le":z.ULE,"compare.ne":lambda x,y:x!=y,
            "compare.eq":lambda x,y:x==y,"select":z.If,"bool.and":z.And,"bool.or":z.Or}[tag](*args)


def symbolic(z,fn,argv,memory):
    """Read-only exact paths. Constants alone decide the bounded four-word loop."""
    blocks={r["id"]:r for r in fn["blocks"]}
    loads=[]
    def visit(label,args,fuel):
        need(fuel>0,"unfinished path")
        block=blocks[label]
        env={p["name"]:v for p,v in zip(block["params"],args,strict=True)}
        for op in block["ops"]:
            a=[env[x] for x in op["args"]]
            if op["op"]=="buffer.load.u64.le":
                key,at=a
                matches=[item for index,item in memory[key] if z.is_true(z.simplify(at==index))]
                need(len(matches)==1,"address not in modeled field set")
                result=matches[0]
                loads.append((key,at))
            else:
                result=evaluate(z,op,a)
            out,=op["out"]
            env[out["name"]]=result
        term=block["term"]
        def follow(edge):
            return visit(edge["target"],[env[k] for k in edge["args"]],fuel-1)
        if term["op"]=="ret":
            name,=term["values"]
            return env[name]
        if term["op"]=="jump":
            return follow(term)
        need(term["op"]=="branch","unexpected term")
        guard=z.simplify(env[term["cond"]])
        if z.is_true(guard):
            return follow(term["then"])
        if z.is_false(guard):
            return follow(term["else"])
        return z.If(guard,follow(term["then"]),follow(term["else"]))
    answer=visit(fn["entry"],argv,48)
    return answer,loads


def record(fn,z):
    idx,role,pos=z.BitVecs("index import_role position",64)
    receipt=[z.BitVec("actual"+str(i),64) for i in range(8)]
    expected=[idx,role]+[z.BitVec("expected"+str(i),64) for i in range(2,8)]
    offset=128+idx*192
    mem={"h":[(offset+40,expected[2]),(offset+48,expected[3])]+
        [(offset+112+32*role+i*8,expected[4+i]) for i in range(4)],
        "r":[(pos+i*8,receipt[i]) for i in range(8)]}
    result,loads=symbolic(z,fn,["h","r",pos,idx,role],mem)
    bounds=z.And(z.ULT(idx,320),z.ULT(role,2),z.UGE(pos,16),z.ULE(pos,40976-64))
    safe=z.And(*[z.ULE(at,{"h":65536,"r":40976}[k]-8) for k,at in loads])
    same=z.And(*[a==b for a,b in zip(receipt,expected,strict=True)])
    return z.And(bounds,z.Or(z.Not(safe),(result==0)!=same))


def membership(fn,z):
    low,i,high,page,cut=z.BitVecs("lo target hi page cut",64)
    mem={"w":[(1032+i*128,low),(1040+i*128,high)]}
    result,loads=symbolic(z,fn,["w",i,cut,page],mem)
    bounds=z.And(z.ULE(low,i),z.ULE(i,high),z.ULT(high,320),z.ULT(page,2),z.UGT(cut,0),z.ULT(cut,320))
    safe=z.And(*[z.ULE(at,131072-8) for k,at in loads])
    # If the closed caller span crosses a cut, the foreign side needs exactly one stub.
    crosses=z.And(z.ULT(low,cut),z.UGE(high,cut))
    foreign=(page==0)==z.UGE(i,cut)
    return z.And(bounds,z.Or(z.Not(safe),result!=z.If(z.And(crosses,foreign),z.BitVecVal(1,64),z.BitVecVal(0,64))))


def eligibility(fn,z):
    i,n,left,right,conflicts=z.BitVecs("cut count left_nodes right_nodes split_sccs",64)
    block,=[blk for blk in fn["blocks"] if blk["id"]=="b5"]
    # Starting after verified body and witness accounting in this block.
    active=False
    env={"v81":i,"v73":n,"v116":left,"v122":right,"v132":conflicts,
         "v80":z.BitVec("blocked_count",64)}
    for op in block["ops"]:
        out=op["out"][0]["name"] if op["out"] else None
        if not active and out in ("v106","v107"):
            need(op["op"]=="const","fixed width terms")
            env[out]=evaluate(z,op,[])
        active=active or out=="v133"
        if active:
            env[out]=evaluate(z,op,[env[x] for x in op["args"]])
    branch=block["term"]
    need(active and branch["op"]=="branch" and branch["then"]["target"]=="b7"
         and branch["else"]["target"]=="b12","eligibility branch")
    allowed=env[branch["cond"]]
    valid=z.And(z.ULT(i,n),z.UGT(i,0),z.ULE(n,320))
    # Independent arithmetic: suffix count <= 192 iff cut+192 >= n.
    intended=z.And(z.ULE(i,192),z.UGE(i+192,n),z.ULE(left,262144),z.ULE(right,262144),conflicts==0)
    return z.And(valid,allowed!=intended)


def main():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--solver-dir",type=Path,action="append",default=[])
    opts,rest=p.parse_known_args()
    sys.argv[1:]=rest
    args,c,*_=b.setup()
    ctrl,identity=b.kernel()
    from hepta.hia_program import verify_program
    import runpy,material
    need(b.sha((material.HERE/"SHA256SUMS").read_bytes())==b.PREVIOUS,"solver adapter")
    solve=runpy.run_path(str(material.HERE/"prove.py"))["solve"]
    sys.path.extend(str(k.resolve(strict=True)) for k in opts.solver_dir)
    import z3,cvc5
    results={}
    for name,model,field,value in (("match",record,"v96",24),("included",membership,"v46",1032),
                                   ("pick",eligibility,"v145",262145)):
        for mutant in (False,True):
            doc=ctrl.as_dict()
            fn,=[item for item in doc["functions"] if item["name"]==name]
            if mutant:
                op,=[op for block in fn["blocks"] for op in block["ops"] if op["out"] and
                     op["out"][0]["name"]==field]
                need(op["op"]=="const","single literal")
                op["attrs"]["value"]=value
            typed=verify_program(doc)
            need((typed.sha256==b.KERNEL)==(not mutant),"typed controller")
            answer=solve(z3,cvc5,model(fn,z3),"sat" if mutant else "unsat")
            results[name+("_mutant" if mutant else "")]=dict(answer,core=typed.sha256)
    c.parent.checkout(c.h)
    return dict(queries=results,program=identity,z3=z3.get_version_string(),cvc5=cvc5.__version__,
                assume_validated_records=True,assume_exact_cut_costs=True,global_proof=False,mutation_execution=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(main()))
