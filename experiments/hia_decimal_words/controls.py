"""Independent guard equivalence and actual fallback behavior on short targets."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import tempfile
import z3 as z

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared import env,body,digest,require

WRITER=b"""
fn probe(out:mutbuf) -> (u32) effects(read,write,trap) entry(e)
block e(out:mutbuf)
  position:usize = const() {"value":1}
  value:u64 = const() {"value":1234605616436508552}
  _ = call(out,position,value) {"function":"write_u64"}
  done:u32 = const() {"value":7}
  ret(done)
end
"""


def proof():
    offset,n=z.BitVecs("position n",64)
    tests=[]
    for width in (2,4,8):
        permit=z.And(z.UGE(n,width),z.ULE(offset,n-width))
        exact=z.And(*(z.ULT(offset+i,n) for i in range(width)))
        solver=z.SolverFor("QF_BV")
        solver.add(z.ULE(n,env.LIMIT),permit!=exact)
        query=solver.to_smt2()
        require(solver.check()==z.unsat,"unsafe combining guard")
        tests.append(dict(width=width,disagreement="unsat",query_sha256=digest(query.encode())))
    return tests


def audit(tmp,repo):
    env.snapshot(tmp)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from wide import WordPlan
    from recognize import recognize
    from emulate import Machine,A,U,CODE
    from validate import OUT
    src=env.source_text(repo)
    pre=src.split(b"fn unsigned_decimal(",1)[0]
    p=verify_program(assemble_program(pre+WRITER.lstrip()))
    obj,meta=WordPlan(p,"probe").build("subject")
    text=body(obj,"subject")
    require(meta["guarded_sites"]==1,"expected one fast path")
    # Out-of-range candidates must still perform exactly the stores that
    # preceded the first failing byte in the unfused HIA helper.
    for size in range(17):
        peer=Machine(text)
        peer.m.mem_map(OUT,4096,U.UC_PROT_READ|U.UC_PROT_WRITE)
        peer.m.mem_write(OUT,b"\x9e"*32)
        try:
            answer=peer.raw(OUT,size)
        except U.UcError as e:
            require(size<9 and e.errno==U.UC_ERR_EXCEPTION and peer.m.reg_read(A.UC_ARM64_REG_PC)==CODE+meta["trap"],
                    "wrong trap")
        else:
            require(size>=9 and answer==7,"unchecked store or result")
            peer.preserved()
        written=min(8,max(0,size-1))
        expected=b"\x9e"+bytes.fromhex("8877665544332211")[:written]+b"\x9e"*(31-written)
        require(bytes(peer.m.mem_read(OUT,32))==expected,"different partial effects")
    helpers={f["name"]:f for f in p.as_dict()["functions"]}
    named=helpers["write_u64"]
    require(recognize(named)==recognize(dict(named,name="other")),"name-dependent")
    changed=[]
    for pat,new in ((b'{"value":56}',b'{"value":55}'),(b'{"value":7}',b'{"value":6}')):
        prefix,payload=pre.split(b"fn write_u64(",1)
        altered=prefix+b"fn write_u64("+payload.replace(pat,new,1)
        require(altered!=pre,"missing mutation")
        q=verify_program(assemble_program(altered+WRITER.lstrip()))
        target=next(f for f in q.as_dict()["functions"] if f["name"]=="write_u64")
        require(recognize(target) is None,"mutated codec accepted")
        changed.append(q.sha256)
    return dict(bounds=proof(),solver=z.get_version_string(),name_independent=True,negative=changed,
                scalar_traps=9,successful_guards=8,body_sha256=digest(text))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=env.HERE.parents[1])
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),p.parse_args().hepta),indent=2,sort_keys=True))
