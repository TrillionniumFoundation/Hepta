"""Negative controls for the Core proof. Never compile or run an altered inspector."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prove_inspect_pair import Helpers,Invert,gate,loop,advisor,dual,fixed,pin,need,wire


class Counterexample(Helpers):
    """Require an actual counterexample at the chosen obligation."""
    def __init__(self,fns,goal):
        super().__init__(fns)
        self.goal=goal
        self.hit=None

    def prove(self,label,bad):
        # Only the first named obligation needs a witness. No timeout,
        # parse failure or unknown result counts as a counterexample.
        if label!=self.goal:return
        need(self.hit is None,"unique mutation target")
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=15000)
        solver.add(bad)
        sha=pin(solver.to_smt2().encode())
        need(solver.check()==z.sat,"inspector change must admit a counterexample")
        model=solver.model()
        self.hit=dict(query=label,smt2_sha256=sha,result="sat",
                      witness={d.name():model[d].as_long() for d in model.decls()})


def run():
    raw=fixed(HERE/"inspect_loop_pair.hepta",gate.SOURCE,65536)
    def functions(source):
        doc=loop.assemble_program(source)
        items=loop.proof.verify_program(doc).as_dict()["functions"]
        return doc.sha256,{fn["name"]:fn for fn in items}
    def mutation(old,new):
        need(raw.count(old)==1,"one source edit")
        digest,fns=functions(raw.replace(old,new))
        need(digest!=gate.CORE,"distinct changed Core")
        return digest,fns
    frozen=json.loads(fixed(HERE/"strategy.json",advisor.POLICY,1<<20))
    packets=[bytes.fromhex(row["packet"]) for row in frozen["selected"]]
    requests=[p[:2]+b"\xff"+p[3:] for p in packets]
    digest,original=functions(raw)
    need(digest==gate.CORE and len(set(requests))==248,"fixed input scope")
    query=bytes.fromhex("2000ff022b00000000666f6c645f6c6f6f70")
    answer=packets[requests.index(query)]
    data,reply=Invert(original,query).unique()
    ix=loop.proof.PLANS.index("a+b")*8+answer[2]
    iid,=[r for r in dual.ledger() if r[0]==ix]
    need(reply==answer and iid[1:3]==(pin(data[:65544]),pin(data[65544:])),"positive reference")
    proofs=[]
    for old,new,goal in (
        (b"required:usize = const 131106",b"required:usize = const 131105","exact frame"),
        (b"placeholder:u64 = const 255",b"placeholder:u64 = const 0","exact request domain"),
        (b"bool.and(alive,equal)",b"bool.and(equal,equal)","sticky take 1"),
        (b"stride:u64 = const 8",b"stride:u64 = const 9","padding safety and progress")):
        actual,fns=mutation(old,new)
        probe=Counterexample(fns,goal)
        probe.run(requests)
        need(probe.hit is not None,"missing counterexample")
        proofs.append(dict(core=actual,**probe.hit))
    gaps=[]
    for old,new in (
        (b"entry_offset:u64 = const 512",b"entry_offset:u64 = const 513"),
        (b"at504:u64 = const 504",b"at504:u64 = const 496")):
        actual,fns=mutation(old,new)
        try:Invert(fns,query).unique()
        except ValueError as error:
            need(str(error)=="byte constraints must partition both complete files","gap diagnosis")
            gaps.append(dict(core=actual,error=str(error)))
        else:raise ValueError("unconstrained bytes accepted")

    changed=[]
    for old,new,side in (
        (b"add_x:u64 = const 1",b"add_x:u64 = const 41","x86"),
        (b"ret_arm:u64 = const 3596551104",b"ret_arm:u64 = const 3596551105","a64"),
        (b"split:u8 = const 1",b"split:u8 = const 0","reply")):
        actual,fns=mutation(old,new)
        candidate,out=Invert(fns,query).unique()
        differences=[i for i,(a,b) in enumerate(zip(reply+data,out+candidate,strict=True)) if a!=b]
        need(len(differences)==1,"one required byte changes")
        pos,=differences
        expected="reply" if pos<18 else "x86" if pos<65562 else "a64"
        need(expected==side,"changed image identity")
        changed.append(dict(core=actual,region=side,offset_in_reply_or_frame=pos,
                            before=(reply+data)[pos],after=(out+candidate)[pos]))
    return dict(schema="hepta.hia.dual-inspector-controls.v1",driver=pin(Path(__file__).read_bytes()),
                checker=pin((HERE/"prove_inspect_pair.py").read_bytes()),core=gate.CORE,
                solver=z.get_version_string(),sat=proofs,unconstrained=gaps,changed_required_bytes=changed,
                evaluated_query=query.hex(),altered_cores=len(proofs)+len(gaps)+len(changed),
                executed_machine_code=False)


if __name__=="__main__":
    sys.stdout.buffer.write(wire(run())+b"\n")
