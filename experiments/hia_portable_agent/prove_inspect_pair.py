"""A byte-constraint proof over just the reviewed dual inspector's verified HIA Core.

The selector packet is finite. After its domain check, each reachable PC
is fixed, or it is zero on an earlier byte mismatch. Offsets never come from
the candidate ELF. Decode the Core, not the byte lengths printed in ELF.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inspect_loop_pair as gate
from inspect_loop_pair import loop,advisor,dual
from check_loop import need,pin,fixed
from choose_loop import wire

FRAME=131106
SX=18
SA=65562
WIDTH={"u8":8,"u32":32,"u64":64,"usize":64}
SOURCE,DEST,SCRATCH=object(),object(),object()
ENTRY="inspect_pair"
BV=z.BitVecVal


def block(fns,name,at=None):
    f=fns[name]
    b,=[b for b in f["blocks"] if b["id"]==(at or f["entry"])]
    return b


def steps(b,actual,op):
    env={p["name"]:v for p,v in zip(b["params"],actual,strict=True)}
    for node in b["ops"]:
        need(node["op"] in ("call","int.cast","const") or not node["attrs"],"unknown attributes")
        vals=[env[key] for key in node["args"]]
        out=node["out"]
        need(len(out)<=1,"single SSA value")
        ret=op(node["op"],vals,node["attrs"],out[0]["type"] if out else None)
        need((ret is None)==(not out),"SSA result")
        if out:
            env[out[0]["name"]]=ret
    return b["term"],env


def values(edge,env):
    return [env[x] for x in edge["args"]]


def result(t,e):
    need(t["op"]=="ret" and len(t["values"])==1,"one return")
    return e[t["values"][0]]


class Helpers:
    """Execute the verified entry tests and the basic inspection primitives."""
    def __init__(self,fns):
        self.fns=fns
        self.reads=[]
        self.shifts=[]
        self.length,self.capacity,self.loaded=z.BitVecs("length capacity loaded",64)
        self.prefix=[z.BitVec(f"b{i}",8) for i in range(18)]
        self.query=False
        self.proofs=[]

    def op(self,k,args,attrs,kind):
        if k=="const":
            return BV(attrs["value"],WIDTH[kind])
        if k=="buffer.len":
            buf,=args
            need(buf is SOURCE or buf is DEST,"size region")
            return self.length if buf is SOURCE else self.capacity
        if k in ("buffer.load","buffer.load.u64.le"):
            buf,pos=args
            need(buf is SOURCE,"inspector input")
            n=1 if k=="buffer.load" else 8
            self.reads.append((pos,n))
            if not self.query:
                need(n==8,"modeled word")
                return self.loaded
            off=z.simplify(pos).as_long()
            need(off+n<=18,"field read")
            b=self.prefix[off:off+n]
            return b[0] if n==1 else z.Concat(*reversed(b))
        if k=="int.cast":
            x,=args
            w=WIDTH[kind]
            need(attrs=={"mode":"wrap"} and x.size()<=w,"widen or preserve")
            return z.ZeroExt(w-x.size(),x)
        if k=="call":
            target=attrs["function"]
            need(target in ("octet","sign"),"packet helper")
            return result(*steps(block(self.fns,target),args,self.op))
        if k=="bool.not":return z.Not(args[0])
        if k=="select":return z.If(*args)
        a,b=args
        if k=="compare.eq":return a==b
        if k=="compare.lt":return z.ULT(a,b)
        if k=="compare.ge":return z.UGE(a,b)
        if k=="bool.and":return z.And(a,b)
        if k=="bool.or":return z.Or(a,b)
        if k=="int.add.wrap":return a+b
        if k=="int.mul.wrap":return a*b
        if k=="int.sub.wrap":return a-b
        if k=="bit.and":return a&b
        if k=="int.shr.checked":
            self.shifts.append(z.UGE(b,a.size()))
            return z.LShR(a,b)
        raise ValueError(k)

    def prove(self,label,bad):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=15000)
        solver.add(bad)
        sha=pin(solver.to_smt2().encode())
        answer=solver.check()
        need(answer==z.unsat,label+" "+str(answer))
        self.proofs.append(dict(query=label,sha256=sha,result="unsat"))

    def read_offset(self):
        (pos,n),=self.reads
        need(n==8,"one unaligned u64")
        self.reads.clear()
        return pos

    def run(self,requests):
        self.query=True
        t,e=steps(block(self.fns,ENTRY),[SOURCE,DEST,SCRATCH],self.op)
        need(not self.reads and t["op"]=="branch" and t["then"]["target"]=="request",
             "first access after length check")
        self.prove("exact frame",e[t["cond"]]!=z.And(self.length==FRAME,z.UGE(self.capacity,18)))
        t,e=steps(block(self.fns,ENTRY,"request"),values(t["then"],e),self.op)
        need(len(self.reads)==11 and t["op"]=="branch" and t["then"]["target"]=="bodies",
             "query field access")
        self.query=False
        self.reads.clear()
        encoded=z.Concat(*self.prefix)
        exact=z.Or(*(encoded==int.from_bytes(r,"big") for r in requests))
        self.prove("exact request domain",e[t["cond"]]!=exact)
        need(not self.shifts,"header uses no shifts")

        pc,wanted,x,y=z.BitVecs("pc wanted x y",64)
        for width in range(1,9):
            args=[SOURCE,pc,wanted,BV(width,64)]
            ret=result(*steps(block(self.fns,"take"),args,self.op))
            offset=self.read_offset()
            mask=(1<<(8*width))-1
            reference=z.If(z.And(pc!=0,(self.loaded&mask)==wanted),pc+width,BV(0,64))
            self.prove("sticky take "+str(width),z.And(z.ULE(pc,FRAME-8),
                z.Or(*self.shifts,offset!=pc,ret!=reference)))
            self.shifts.clear()

        eq=result(*steps(block(self.fns,"word"),[SOURCE,x,y,wanted],self.op))
        offset=self.read_offset()
        self.prove("header word",z.Or(offset!=x+y,eq!=(self.loaded==wanted)))

        # scan reaches the final eight-byte window even for an unaligned
        # final cursor. It may overlap already known zero bytes.
        t,e=steps(block(self.fns,"blank"),[SOURCE,x,y],self.op)
        need(t["op"]=="jump" and t["target"]=="scan","padding initial edge")
        buf,first,limit=values(t,e)
        need(buf is SOURCE and not self.reads,"padding region")
        self.prove("initial window",z.Or(first!=x,limit!=y-8))
        t,e=steps(block(self.fns,"blank","scan"),[SOURCE,pc,limit],self.op)
        at=self.read_offset()
        need(t["op"]=="branch" and t["then"]["target"]=="scan" and
             t["else"]["target"]=="done","padding edges")
        again=e[t["cond"]]
        raw,nxt,stop=values(t["then"],e)
        done=result(*steps(block(self.fns,"blank","done"),values(t["else"],e),self.op))
        need(raw is SOURCE and not self.reads and not self.shifts,"padding exact accesses")
        valid=z.And(z.ULE(y,FRAME),z.ULE(x,limit),z.UGE(y,8),z.ULE(x,pc),z.ULT(pc,y))
        self.prove("padding safety and progress",z.And(valid,z.Or(
            z.ULT(at,x),z.UGT(at,limit),z.UGT(at,pc),
            again!=z.And(z.ULT(pc,limit),self.loaded==0),
            z.And(again,z.Or(stop!=limit,nxt!=at+8,z.ULE(nxt,pc),z.UGE(nxt,y))),
            z.And(z.Not(again),z.Or(done!=(self.loaded==0),z.And(done,at+8!=y))))))


@dataclass(frozen=True)
class Constraint:
    # Conjunction of immutable input slice equalities.
    pieces:tuple


@dataclass(frozen=True)
class Conditional:
    # An unsigned value under the listed assumptions. For a cursor the
    # value is known to be zero on every other path, including prior failure.
    value:int
    pieces:frozenset
    cursor:bool=False


def conditional(v):
    if isinstance(v,Conditional):return v
    need(type(v) is int,"unsigned integer")
    return Conditional(v,frozenset())


class Invert:
    """Invert each remaining accepted path to a set of exact byte constraints."""
    def __init__(self,fns,query):
        self.fns=fns
        self.request=query
        self.pieces=set()
        self.output=None
        self.takes=0
        self.budget=512
        self.tests=[]

    def call(self,name,args):
        # These three summaries are established by Helpers.run. Every
        # concrete use must discharge the summary's size preconditions.
        if name=="take":
            buf,pc,w,n=args
            need(buf is SOURCE and type(n) is int and 1<=n<=8,"take preconditions")
            cur,val=conditional(pc),conditional(w)
            need((not cur.pieces or cur.cursor) and 0<cur.value<=FRAME-8,
                 "cursor is zero or a safe nonzero address")
            need(val.pieces<=cur.pieces and 0<=val.value<(1<<(8*n)),
                 "expected instruction fixed whenever the cursor is live")
            equality=cur.value,val.value.to_bytes(n,"little")
            self.takes+=1
            return Conditional(cur.value+n,cur.pieces|{equality},True)
        if name=="word":
            buf,base,offset,w=args
            need(buf is SOURCE and 0<=base+offset<=FRAME-8,"header access")
            return Constraint(((base+offset,w.to_bytes(8,"little")),))
        if name=="blank":
            buf,first,end=args
            need(buf is SOURCE and 18<=first<=end-8 and end<=FRAME,"padding preconditions")
            return Constraint(((first,bytes(end-first)),))
        at=None
        while True:
            self.budget-=1
            need(self.budget>=0,"finite specialized path")
            t,e=steps(block(self.fns,name,at),args,self.op)
            if t["op"]=="ret":return result(t,e)
            if t["op"]=="jump":
                edge=t
            else:
                need(t["op"]=="branch","known control flow")
                test=e[t["cond"]]
                if name==ENTRY:
                    need(t["else"]["target"]=="reject" and not t["else"]["args"] and self.output is None,
                         "all rejections return before writes")
                    self.tests.append(t["then"]["target"])
                    if isinstance(test,Constraint):
                        self.pieces.update(test.pieces)
                    else:need(test is True,"accepted request must pass its header tests")
                    edge=t["then"]
                else:
                    need(type(test) is bool,"branch cannot depend on ELF input")
                    edge=t["then" if test else "else"]
            at=edge["target"]
            args=values(edge,e)
            if name==ENTRY:
                # All equalities on cursors passed beyond this test now hold.
                for i,a in enumerate(args):
                    if isinstance(a,Conditional):
                        need(a.pieces<=self.pieces,"discarded cursor condition")
                        args[i]=a.value

    def op(self,k,args,attrs,kind):
        if k=="const":
            v=attrs["value"]
            if kind=="bool":
                need(type(v) is bool,"boolean literal")
            else:need(type(v) is int and 0<=v<1<<WIDTH[kind],"unsigned literal")
            return v
        if k=="call":return self.call(attrs["function"],args)
        if k=="buffer.len":
            buf,=args
            need(buf is SOURCE or buf is DEST,"known buffers")
            # Per Helpers.run, all capacities >= 18 pass. Length is observed
            # only by this initial branch, before the fixed input path.
            need(not self.tests,"no later capacity dependence")
            return FRAME if buf is SOURCE else 18
        if k=="buffer.copy_range":
            dst,src,a,b,count=args
            need(dst is DEST and src is SOURCE and self.output is None and (a,b,count)==(0,0,18)
                 and self.tests[-1]=="finish","complete reply copy")
            self.output=bytearray(self.request)
            return None
        if k=="buffer.store":
            dst,offset,b=args
            need(dst is DEST and offset==2 and self.output is not None and 0<=b<=1 and
                 self.tests[-1]=="finish","only decision byte overwritten")
            self.output[2]=b
            return None
        if k in ("buffer.load","buffer.load.u64.le"):
            buf,at=args
            n=1 if k=="buffer.load" else 8
            need(buf is SOURCE and 0<=at<=18-n,"only direct request accesses")
            return int.from_bytes(self.request[at:at+n],"little")
        if k=="select":
            cond,yes,no=args
            need(type(cond) is bool,"select independent of images")
            return yes if cond else no
        if k=="bool.not":
            val,=args
            need(type(val) is bool,"constant negation")
            return not val
        if k=="int.cast":
            v,=args
            need(attrs=={"mode":"wrap"} and type(v) is int,"constant cast")
            return v&((1<<WIDTH[kind])-1)
        a,b=args
        if k=="bool.and" and isinstance(a,Constraint) and isinstance(b,Constraint):
            return Constraint(a.pieces+b.pieces)
        if k=="compare.lt" and a==0 and isinstance(b,Conditional):
            need(b.cursor and b.value>0,"success iff all cursor constraints hold")
            return Constraint(tuple(b.pieces))
        if k in ("bool.and","bool.or"):
            need(type(a) is type(b) is bool,"concrete booleans")
            return (a and b) if k=="bool.and" else (a or b)
        x,y=conditional(a),conditional(b)
        i,j=x.value,y.value
        guards=x.pieces|y.pieces
        if k.startswith("compare."):
            need(not guards,"comparison independent of candidate")
            return {"compare.eq":i==j,"compare.lt":i<j,"compare.ge":i>=j}[k]
        if k=="int.add.wrap":value=i+j
        elif k=="int.sub.wrap":value=i-j
        elif k=="int.mul.wrap":value=i*j
        elif k=="bit.or":value=i|j
        elif k=="int.shl.checked":
            need(not y.pieces and j<WIDTH[kind],"checked shift amount on all paths")
            value=i<<j
        else:raise ValueError("unsupported operation "+k)
        value&=(1<<WIDTH[kind])-1
        return Conditional(value,guards) if guards else value

    def unique(self):
        code=self.call(ENTRY,[SOURCE,DEST,SCRATCH])
        need(self.tests==["request","bodies","wrappers","padding","finish"] and code==18 and self.output,
             "only successful path")
        chunks=[]
        cursor=18
        for offset,raw in sorted(self.pieces):
            need(offset==cursor and len(raw)>0,"byte constraints must partition both complete files")
            chunks.append(raw)
            cursor+=len(raw)
        need(cursor==FRAME,"entire input constrained")
        return b"".join(chunks),bytes(self.output)


def run():
    raw=fixed(HERE/"inspect_loop_pair.hepta",gate.SOURCE,65536)
    doc=loop.assemble_program(raw)
    need(doc.sha256==gate.CORE,"inspector Core")
    program=loop.proof.verify_program(doc).as_dict()
    fns={fn["name"]:fn for fn in program["functions"]}
    need(len(fns)==16 and program["schema"]=="hepta.hia.program.v9","reviewed functions")
    failure=block(fns,ENTRY,"reject")
    node,=failure["ops"]
    need(node["op"]=="const" and node["attrs"]["value"]==0xffffffff and
         failure["term"]["op"]=="ret" and failure["term"]["values"]==[node["out"][0]["name"]],
         "ordinary rejection with no side effects")
    frozen=json.loads(fixed(HERE/"strategy.json",advisor.POLICY,1<<20))
    requests={}
    for row in frozen["selected"]:
        output=bytes.fromhex(row["packet"])
        request=output[:2]+b"\xff"+output[3:]
        requests[request]=output
    need(len(requests)==len(frozen["selected"])==248,"all distinct accepted request prefixes")
    model=Helpers(fns)
    model.run(requests)
    ledger={r[0]:r for r in dual.ledger()}
    frames=[]
    sizes=[]
    for query,answer in requests.items():
        inverse=Invert(fns,query)
        data,out=inverse.unique()
        need(out==answer and len(data)==131088,"reply matches frozen policy")
        plan="a"+"".join(chr(query[3+j])+chr(97+j) for j in range(1,query[3]))
        idx=loop.proof.PLANS.index(plan)*8+4*int(query[0]==64)+2*query[1]+out[2]
        need(ledger[idx][1:3]==(pin(data[:65544]),pin(data[65544:])),
             "unique solution matches both external image inventories")
        frames.append([idx,pin(query+data),out.hex()])
        sizes.append([idx,inverse.takes,len(inverse.pieces)])
    frames.sort()
    need(pin(wire(frames))==gate.FRAMES,"ordered pair identities")
    return dict(schema="hepta.hia.dual-inspector-constraints.v1",driver=pin(Path(__file__).read_bytes()),
                source=gate.SOURCE,core=gate.CORE,policy=advisor.POLICY,
                solver=z.get_version_string(),queries=model.proofs,unsat=len(model.proofs),
                unique_accepted_frames=len(frames),constrained_candidate_bytes_per_frame=FRAME-18,
                constrained_candidate_bytes=len(frames)*(FRAME-18),ordered_frames_sha256=gate.FRAMES,
                calls_and_partitions_sha256=pin(wire(sorted(sizes))),
                assumptions=["Verified HIA Core under the modeled primitive semantics.",
                             "Independent valid source, output and scratch regions, unsigned usize64.",
                             "No concurrent mutation. SHA-256 binds independently reviewed finite inventories.",
                             "No assertion about compiler correctness, hardware, loader or OS."],
                executed_machine_code=False)


if __name__=="__main__":
    sys.stdout.buffer.write(wire(run())+b"\n")
