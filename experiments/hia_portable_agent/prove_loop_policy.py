"""Bounded symbolic semantics of the reviewed selector Core, with negative controls.

The three primitive regions are disjoint. usize means 64 bits here. Only the
two named source/destination regions may be accessed. Region contents outside
the first 18 bytes never appear in a load or store. No machine code runs.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import loop_policy as advisor
from loop_policy import loop
from check_loop import fixed,need,pin


WIDTH={"u8":8,"u32":32,"u64":64,"usize":64}
BV=z.BitVecVal
SOURCE,DEST,SCRATCH=object(),object(),object()


def wire(data):
    return json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")


def resize(v,w):
    return z.ZeroExt(w-v.size(),v) if w>v.size() else z.Extract(w-1,0,v)


def literal(v):
    val=z.simplify(v)
    need(z.is_bv_value(val),"static access offset")
    return val.as_long()


class Selector:
    def __init__(self,core):
        program=loop.proof.verify_program(core).as_dict()
        self.functions={f["name"]:f for f in program["functions"]}
        need(program["schema"]=="hepta.hia.program.v9" and
             set(self.functions)=={"recommend","sign","octet"},"reviewed functions")
        self.length=z.BitVec("length",64)
        self.capacity=z.BitVec("capacity",64)
        self.src=[z.BitVec(f"input{i}",8) for i in range(18)]
        self.old=[z.BitVec(f"before{i}",8) for i in range(18)]
        self.reads=[]
        self.writes=[]
        self.hazards=[]
        self.shifts=[]
        self.leaves=self.walk("recommend",None,[SOURCE,DEST,SCRATCH],z.BoolVal(True),self.old,0)
        need(len(self.leaves)==3 and len(self.reads)==12 and len(self.writes)==2 and
             len(self.shifts)==1,"exact path and memory inventory")
        self.good=[leaf for leaf in self.leaves if literal(leaf[1])==18]
        self.bad=[leaf for leaf in self.leaves if literal(leaf[1])==0xffffffff]
        need(len(self.good)==1 and len(self.bad)==2,"closed return codes")
        self.success,_,self.reply=self.good[0]

    def access(self,guard,writing,offset,size):
        need(0<=offset and 0<size and offset+size<=18,"modeled extent")
        region=self.capacity if writing else self.length
        self.hazards.append(z.And(guard,z.ULT(region,offset+size)))
        (self.writes if writing else self.reads).append(guard)

    def walk(self,name,at,actual,guard,initial,depth):
        need(depth<=4,"unexpected recursion")
        fn=self.functions[name]
        block,=[b for b in fn["blocks"] if b["id"]==(at or fn["entry"])]
        env={p["name"]:v for p,v in zip(block["params"],actual,strict=True)}
        dst=initial.copy()
        for operation in block["ops"]:
            key=operation["op"]
            args=[env[x] for x in operation["args"]]
            attrs=operation["attrs"]
            out=operation["out"]
            need(len(out)<=1,"single result")
            if key not in ("const","int.cast","call"):
                need(not attrs,"unknown attributes")
            result=None
            if key=="const":
                result=BV(attrs["value"],WIDTH[out[0]["type"]])
            elif key=="buffer.len":
                region,=args
                need(region is SOURCE or region is DEST,"known extent")
                result=self.length if region is SOURCE else self.capacity
            elif key in ("buffer.load","buffer.load.u64.le"):
                buf,off=args
                need(buf is SOURCE,"read only input")
                i=literal(off)
                n=1 if key=="buffer.load" else 8
                self.access(guard,False,i,n)
                result=self.src[i] if n==1 else z.Concat(*reversed(self.src[i:i+n]))
            elif key=="buffer.copy_range":
                dest,src,a,b,size=args
                need(dest is DEST and src is SOURCE,"disjoint copy")
                i,j,n=map(literal,(a,b,size))
                self.access(guard,False,j,n)
                self.access(guard,True,i,n)
                dst[i:i+n]=self.src[j:j+n]
            elif key=="buffer.store":
                dest,pos,v=args
                need(dest is DEST and v.size()==8,"one output byte")
                i=literal(pos)
                self.access(guard,True,i,1)
                dst[i]=v
            elif key=="int.cast":
                need(attrs=={"mode":"wrap"},"unsigned cast")
                result=resize(args[0],WIDTH[out[0]["type"]])
            elif key=="int.shr.checked":
                x,count=args
                self.shifts.append(z.And(guard,z.UGE(count,x.size())))
                result=z.LShR(x,count)
            elif key=="int.sub.wrap":
                result=args[0]-args[1]
            elif key=="bit.and":
                result=args[0]&args[1]
            elif key=="select":
                result=z.If(*args)
            elif key=="compare.eq":
                result=args[0]==args[1]
            elif key=="compare.ge":
                result=z.UGE(*args)
            elif key=="compare.lt":
                result=z.ULT(*args)
            elif key=="bool.and":
                result=z.And(*args)
            elif key=="bool.or":
                result=z.Or(*args)
            elif key=="bool.not":
                result=z.Not(*args)
            elif key=="call":
                target=attrs["function"]
                need(target in ("sign","octet") and name=="recommend","fixed call graph")
                before=len(self.writes)
                (subguard,result,_),=self.walk(target,None,args,guard,dst,depth+1)
                need(guard.eq(subguard) and len(self.writes)==before,"straight-line read helper")
            else:
                raise ValueError("unsupported instruction "+key)
            need(bool(out)==(result is not None),"SSA outputs")
            if out:
                tag=out[0]["type"]
                need(z.is_bool(result) if tag=="bool" else result.size()==WIDTH[tag],"typed value")
                env[out[0]["name"]]=result
        term=block["term"]
        if term["op"]=="ret":
            value,=term["values"]
            return [(guard,env[value],dst)]
        need(term["op"]=="branch" and name=="recommend","conditional edges only")
        cond=env[term["cond"]]
        leaves=[]
        for arm,test in (("then",cond),("else",z.Not(cond))):
            edge=term[arm]
            values=[env[x] for x in edge["args"]]
            leaves.extend(self.walk(name,edge["target"],values,z.And(guard,test),dst,depth+1))
        return leaves

    def properties(self,pairs):
        shape=z.And(self.length==18,z.UGE(self.capacity,18))
        # These 248 independent input/output pairs are read from the frozen
        # table. There is no arity, sign or mask test in the reference.
        query=z.Concat(*self.src)
        answer=z.Concat(*self.reply)
        accepted=z.Or(*(query==q for q,a in pairs))
        wrong=z.Or(*(z.And(query==q,answer!=a) for q,a in pairs))
        guards=[p for p,_,_ in self.leaves]
        overlaps=[z.And(g,h) for i,g in enumerate(guards) for h in guards[:i]]
        changed=[z.And(g,z.Or(*(a!=b for a,b in zip(dst,self.old,strict=True))))
                 for g,_,dst in self.bad]
        return {
            "partition":z.Or(z.Not(z.Or(*guards)),*overlaps),
            "bounds":z.Or(*self.hazards),
            "shift":z.Or(*self.shifts),
            "no_data_access_before_size_check":z.And(z.Not(shape),z.Or(*self.reads,*self.writes)),
            "rejection_has_no_writes":z.Or(z.And(z.Not(self.success),z.Or(*self.writes)),*changed),
            "exact_domain":self.success!=z.And(shape,accepted),
            "complete_answer":z.And(self.success,wrong),
        }


def check(name,formula,model,*,sat=False):
    solver=z.SolverFor("QF_BV")
    solver.set(timeout=15000)
    solver.add(formula)
    smt=solver.to_smt2().encode("ascii")
    status=solver.check()
    need(status==(z.sat if sat else z.unsat),name+" solver returned "+str(status))
    row=dict(query=name,result=str(status),smt2_sha256=pin(smt))
    if sat:
        witness=solver.model()
        val=lambda x:witness.eval(x,model_completion=True).as_long()
        row["length"]=val(model.length)
        row["capacity"]=val(model.capacity)
        row["input_prefix"]=bytes(val(x) for x in model.src[:min(18,row["length"])]).hex()
    return row


def run():
    raw=fixed(HERE/"recommend_loop.hepta",advisor.SOURCE,65536)
    core=loop.assemble_program(raw)
    need(core.sha256==advisor.CORE,"selector identity")
    frozen=json.loads(fixed(HERE/"strategy.json",advisor.POLICY,1<<20))
    pairs=[]
    for item in frozen["selected"]:
        output=bytes.fromhex(item["packet"])
        need(len(output)==18 and output[2] in (0,1),"frozen response")
        request=output[:2]+b"\xff"+output[3:]
        pairs.append((int.from_bytes(request,"big"),int.from_bytes(output,"big")))
    need(len(pairs)==len(set(q for q,a in pairs))==248,"distinct accepted requests")
    clean=Selector(core)
    proofs=[check(k,f,clean) for k,f in clean.properties(pairs).items()]
    controls=[]
    for label,key,old,new in (
        ("wrong_chain_mask","complete_answer",b"chain32:u64 = const 30",b"chain32:u64 = const 31"),
        ("allow_preset","exact_domain",b"placeholder:u64 = const 255",b"placeholder:u64 = const 0"),
        ("short_buffer","bounds",b"size:usize = const 18",b"size:usize = const 17")):
        need(raw.count(old)==1,"single mutation")
        other=loop.assemble_program(raw.replace(old,new))
        changed=Selector(other)
        formula=changed.properties(pairs)[key]
        concrete=z.And(formula,changed.length==(17 if key=="bounds" else 18),changed.capacity==18)
        entry=check(label,concrete,changed,sat=True)
        entry["core"]=other.sha256
        controls.append(entry)
    return dict(schema="hepta.hia.frozen-loop-symbolic.v1",checker=pin(Path(__file__).read_bytes()),
                source=advisor.SOURCE,core=core.sha256,policy_sha256=advisor.POLICY,
                valid_packets=len(pairs),paths=len(clean.leaves),solver=z.get_version_string(),
                proofs=proofs,controls=controls,
                scope="Selector Core only. Disjoint valid regions, unsigned 64-bit usize. No ELF semantics.")


if __name__=="__main__":
    sys.stdout.buffer.write(wire(run())+b"\n")
