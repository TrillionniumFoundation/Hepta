"""Check the three composition functions on their verified primitive Core.

Calls into the selector, emitter and linker are abstract. Each may return
any u32 and may fill only its mutable arguments. These queries concern
normal returns and the wrapper's own accesses, status and frame layout.
"""
from __future__ import annotations

from dataclasses import dataclass,field
from pathlib import Path
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fused_loop as fused
from fused_loop import loop
from check_loop import need,pin
from choose_loop import wire


BV=z.BitVecVal
BAD=BV(0xffffffff,32)
OOM=BV(0xfffffffe,32)
WIDTH={"u64":64,"usize":64,"u32":32}
INNER={"pipeline","object_stage","finish"}


@dataclass
class State:
    lengths:dict
    owners:set=field(default_factory=set)
    loans:dict=field(default_factory=dict)
    allocations:int=0
    borrows:int=0
    copies:int=0
    calls:tuple=()

    def split(self):
        return State(dict(self.lengths),set(self.owners),dict(self.loans),self.allocations,
                     self.borrows,self.copies,self.calls)

    def root(self,ref,write=False):
        access,name=ref
        need(name in self.lengths,"known living region")
        if access in ("read","mut"):
            need(self.loans.get(name)==access,"active loan")
        else:
            need(name not in self.loans,"suspended root")
        if write:
            need(access in ("out","mut"),"write permission")
        return name


class Model:
    def __init__(self,core):
        program=loop.proof.verify_program(core).as_dict()
        self.functions={f["name"]:f for f in program["functions"]}
        self.nl,self.cap,self.scratch=[z.BitVec(k,64) for k in ("length","capacity","scratch")]
        self.a,self.b=z.Bools("packet_alloc object_alloc")
        self.r,self.o,self.i=[z.BitVec(k,32) for k in ("recommend","object","image")]
        self.obj,self.img=z.ZeroExt(32,self.o),z.ZeroExt(32,self.i)
        self.rows={}
        self.leaves=[]
        state=State({"input":self.nl,"output":self.cap,"work":self.scratch})
        args=[("in","input"),("out","output"),("out","work")]
        for path,result,s in self.call("pipeline",args,z.BoolVal(True),state):
            need(not s.loans and not s.owners and set(s.lengths)=={"input","output","work"},
                 "complete cleanup on every modeled return")
            self.leaves.append((path,result,s))
        need(len(self.leaves)==7,"expected full normal return tree")
        self.post()

    def ensure(self,key,path,predicate):
        self.rows.setdefault(key,[]).append(z.And(path,z.Not(predicate)))

    def extent(self,path,s,name,at,n):
        self.ensure("memory",path,z.And(z.UGE(at+n,at),z.ULE(at+n,s.lengths[name])))

    def call(self,name,args,path,s):
        need(name in INNER,"internal call")
        fn=self.functions[name]
        blocks={b["id"]:b for b in fn["blocks"]}
        def enter(at,vals,pc,state):
            b=blocks[at]
            env={p["name"]:v for p,v in zip(b["params"],vals,strict=True)}
            yield from body(b,0,env,pc,state)
        def body(b,start,env,pc,state):
            for j in range(start,len(b["ops"])):
                op=b["ops"][j]
                kind=op["op"]
                args=[env[k] for k in op["args"]]
                out=op["out"]
                if kind=="call" and op["attrs"]["function"] in INNER:
                    target=op["attrs"]["function"]
                    need((name,target) in (("pipeline","object_stage"),("object_stage","finish")),
                         "acyclic internal graph")
                    for subpath,result,substate in self.call(target,args,pc,state):
                        resumed=dict(env)
                        resumed[out[0]["name"]]=result
                        yield from body(b,j+1,resumed,subpath,substate)
                    return
                values=self.op(op,args,pc,state)
                for p,v in zip(out,values,strict=True):
                    env[p["name"]]=v
            t=b["term"]
            if t["op"]=="ret":
                val,=t["values"]
                yield pc,env[val],state
            elif t["op"]=="jump":
                yield from enter(t["target"],[env[k] for k in t["args"]],pc,state)
            else:
                need(t["op"]=="branch","reviewed CFG")
                cond=env[t["cond"]]
                for arm,test in (("then",cond),("else",z.Not(cond))):
                    edge=t[arm]
                    yield from enter(edge["target"],[env[k] for k in edge["args"]],
                                     z.And(pc,test),state.split())
        yield from enter(fn["entry"],args,path,s)

    def op(self,op,args,pc,s):
        k=op["op"]
        if k not in ("const","int.cast","call"):
            need(not op["attrs"],"unknown attributes")
        if k=="const":
            return [BV(op["attrs"]["value"],WIDTH[op["out"][0]["type"]])]
        if k=="int.cast":
            need(op["attrs"]=={"mode":"wrap"},"unsigned cast")
            w=WIDTH[op["out"][0]["type"]]
            v,=args
            return [z.ZeroExt(w-v.size(),v) if w>v.size() else z.Extract(w-1,0,v)]
        if k=="int.add.wrap":
            value=args[0]+args[1]
            self.ensure("addition",pc,z.UGE(value,args[0]))
            return [value]
        if k=="bool.and":return [z.And(*args)]
        if k=="compare.eq":return [args[0]==args[1]]
        if k=="compare.ge":return [z.UGE(*args)]
        if k=="compare.le":return [z.ULE(*args)]
        if k=="buffer.len":return [s.lengths[s.root(args[0])]]
        if k=="buffer.try_new":
            owner,ok,expected=[("packet",self.a,BV(18,64)),("object",self.b,self.obj)][s.allocations]
            requested,=args
            self.ensure("allocation",pc,z.And(requested==expected,z.ULE(requested,1024)))
            s.allocations+=1
            s.owners.add(owner)
            s.lengths[owner]=z.If(ok,requested,BV(0,64))
            return [("owner",owner),ok]
        if k in ("borrow.read","borrow.mut"):
            root=s.root(args[0])
            access=k.split(".")[1]
            need(root not in s.loans and (access=="read" or root in s.owners),"fresh borrow")
            s.loans[root]=access
            s.borrows+=1
            return [(access,root)]
        if k=="loan.end":
            root=s.root(args[0])
            need(root in s.loans,"active local loan")
            del s.loans[root]
            return []
        if k=="owner.drop":
            root=s.root(args[0])
            need(root in s.owners and root not in s.loans,"free owned region")
            s.owners.remove(root)
            del s.lengths[root]
            return []
        if k=="call":
            callee=op["attrs"]["function"]
            roots=tuple(s.root(arg,j>0) for j,arg in enumerate(args))
            need(len(set(roots))==3,"distinct stage roles")
            s.calls+= (callee,)
            if callee=="sel_recommend":
                need(roots==("input","packet","work"),"selector roles")
                self.ensure("calls",pc,z.And(self.nl==18,s.lengths["packet"]==18))
                return [self.r]
            if callee=="emit_emit":
                need(roots==("packet","work","output"),"emitter roles")
                self.ensure("calls",pc,z.And(self.r==18,s.lengths["packet"]==18,z.UGE(self.scratch,1024)))
                return [self.o]
            need(callee=="link_link" and roots==("object","work","output"),"linker roles")
            self.ensure("calls",pc,z.And(s.lengths["object"]==self.obj,z.UGE(self.obj,656),
                        z.ULE(self.obj,1024),z.UGE(self.scratch,13536),z.UGE(self.cap,5120)))
            return [self.i]
        if k=="buffer.store.u64.le":
            ref,at,value=args
            dest=s.root(ref,True)
            need(dest=="output" and 1<=s.copies<=3,"header writes")
            offset,expected=[(0,int.from_bytes(b"HIALOOP1","little")),(8,self.obj),(16,self.img)][s.copies-1]
            self.extent(pc,s,dest,at,BV(8,64))
            self.ensure("layout",pc,z.And(at==offset,value==expected))
            s.copies+=1
            return []
        if k=="buffer.copy_range":
            dst,src,at,origin,n=args
            d,r=s.root(dst,True),s.root(src)
            expected=[("object","work",0,self.obj),None,None,None,
                      ("output","packet",24,18),("output","object",42,self.obj),
                      ("output","work",42+self.obj,self.img)]
            left,right,expected_at,size=expected[s.copies]
            need((d,r)==(left,right),"data source or destination")
            self.extent(pc,s,d,at,n)
            self.extent(pc,s,r,origin,n)
            self.ensure("layout",pc,z.And(at==expected_at,origin==0,n==size))
            s.copies+=1
            return []
        raise ValueError("unmodeled wrapper operation "+k)

    def post(self):
        valid=z.And(self.nl==18,z.UGE(self.cap,16384),z.UGE(self.scratch,16384))
        obj_ok=z.And(z.UGE(self.obj,656),z.ULE(self.obj,1024))
        img_ok=z.And(z.UGE(self.img,4097),z.ULE(self.img,13536))
        total=42+self.obj+self.img
        complete=z.And(valid,self.a,self.r==18,obj_ok,self.b,img_ok)
        wanted=z.If(z.Not(valid),BAD,z.If(z.Not(self.a),OOM,z.If(z.Or(self.r!=18,z.Not(obj_ok)),BAD,
                 z.If(z.Not(self.b),OOM,z.If(img_ok,z.Extract(31,0,total),BAD)))))
        paths=[]
        for pc,value,s in self.leaves:
            self.ensure("status",pc,value==wanted)
            self.ensure("completion",pc,complete==(s.copies==7))
            self.ensure("capacity",z.And(pc,complete),z.And(z.ULE(total,14602),z.ULE(total,self.cap)))
            if s.copies==7:
                need(s.allocations==2 and s.borrows==6 and
                     s.calls==("sel_recommend","emit_emit","link_link"),"successful stage trace")
            for other in paths:
                self.ensure("partition",pc,z.Not(other))
            paths.append(pc)
        self.ensure("partition",z.BoolVal(True),z.Or(*paths))

    def result(self,key,sat=False):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=15000)
        solver.add(z.Or(*self.rows[key]))
        script=solver.to_smt2().encode("ascii")
        status=solver.check()
        need(status==(z.sat if sat else z.unsat),"unexpected proof status "+key+" "+str(status))
        row=dict(property=key,result=str(status),smt2_sha256=pin(script))
        if sat:
            model=solver.model()
            witness={}
            for v in (self.nl,self.cap,self.scratch,self.a,self.b,self.r,self.o,self.i):
                val=model.eval(v,model_completion=True)
                witness[str(v)]=z.is_true(val) if z.is_bool(val) else val.as_long()
            row["witness"]=witness
        return row


def run():
    raw=fused.reconstruct()
    core=loop.assemble_program(raw)
    need(core.sha256==fused.CORE,"verified composition")
    model=Model(core)
    proofs=[model.result(key) for key in sorted(model.rows)]
    controls=[]
    for key,old,new in (("memory",b"min_cap:usize = const 16384",b"min_cap:usize = const 13536"),
                        ("layout",b"object_at:usize = const 42",b"object_at:usize = const 41"),
                        ("status",b"low:usize = const 4097",b"low:usize = const 4096")):
        need(raw.count(old)==1,"mutation site")
        changed=loop.assemble_program(raw.replace(old,new))
        example=Model(changed).result(key,True)
        example["mutant_core"]=changed.sha256
        controls.append(example)
    return dict(schema="hepta.hia.fused-loop-symbolic.v1",source=fused.SOURCE,core=core.sha256,
                driver=pin(Path(__file__).read_bytes()),solver=z.get_version_string(),
                normal_paths=len(model.leaves),all_modeled_returns_balanced=True,
                proofs=proofs,controls=controls,
                assumptions=["Three disjoint valid host regions, unsigned 64-bit extents.",
                             "Successful allocations supply distinct requested regions. Failed ones yield empty owners.",
                             "Stage calls obey their buffer capabilities and return normally with arbitrary u32.",
                             "Only wrapper accesses, transfers, cleanup, status and frame layout are checked."])


if __name__=="__main__":
    sys.stdout.buffer.write(wire(run())+b"\n")
