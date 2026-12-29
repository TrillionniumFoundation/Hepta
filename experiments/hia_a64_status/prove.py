"""Decode the changed ARM64 post-call region and check every zero-extended u32 result."""
from pathlib import Path
from types import FunctionType
import json
import sys
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hia_a64_assembler')]
import toggle_io as model
from confirm import START,AFTER,END,GEN0,STATUS,need,pin,fixed


def prove(directory):
    old=fixed(directory/'stage0',GEN0)
    new=fixed(directory/'stage3',STATUS)
    fixed(Path(model.__file__),'cf63e75902126c9e56722d5bf83792c5f45beea4011fa5d83db9d6bfd55af5a5')
    fixed(Path(model.body.__file__),'6b0e2ad47c3c8d3233286d57155bc1439b527c773910e9ef072aca1fcfc299ef')
    need(new[AFTER-4:AFTER]==old[AFTER-4:AFTER]==bytes.fromhex('20013fd6'),'call x9')
    need(old[model.WRITE:model.END]==new[model.WRITE+20:END],'write-loop bytes')
    word=z.BitVec('u32_result',32)
    value=z.ZeroExt(32,word)
    regs=[value]+[z.BitVec('incoming_'+str(i),64) for i in range(1,31)]
    paths=[]
    def decode(data,extra):
        # Each invocation has its own branch bounds. The decoder is left untouched.
        ns=dict(model.explore.__globals__,WRITE=model.WRITE+extra,END=model.END+extra)
        explore=FunctionType(model.explore.__code__,ns)
        return explore(data,AFTER,regs.copy(),model.bv(1),model.bv(0))
    def contract(row):
        need(not row.calls,'unexpected syscall')
        if row.kind=='write':
            return z.And(z.UGT(value,0),z.ULE(value,model.CAP),row.regs[19]==value,
                         row.regs[20]==model.DST,row.regs[21]==8)
        need(row.kind=='exit','unexpected handoff')
        return z.Or(z.And(value==0,row.regs[0]==0),
                    z.And(value==0xffffffff,row.regs[0]==2),
                    z.And(z.UGT(value,model.CAP),value!=0xffffffff,row.regs[0]==3))
    rows=decode(new,20)
    def query(label,expr,status):
        solver=z.Solver()
        solver.set(timeout=10000)
        solver.add(expr)
        answer=solver.check()
        need(answer==status,label)
        paths.append(dict(name=label,status=str(answer)))
    for i,row in enumerate(rows):
        query('reachable '+str(i),row.guard,z.sat)
        query('bad transfer '+str(i),z.And(row.guard,z.Not(contract(row))),z.unsat)
    query('uncovered',z.Not(z.Or(*(r.guard for r in rows))),z.unsat)
    query('overlap',z.Or(*(z.And(a.guard,b.guard) for i,a in enumerate(rows) for b in rows[:i])),z.unsat)
    prior=decode(old,0)
    query('old code loses capacity',z.And(value==0xfffffffe,z.Or(*(
          z.And(r.guard,z.Not(contract(r))) for r in prior))),z.sat)
    return dict(schema='hia.experimental.checked-u32-result.v1',driver=pin(Path(__file__).read_bytes()),
                z3=z.get_version_string(),header=pin(new[START:END]),after_call=AFTER,stop_at_write=model.WRITE+20,
                old=GEN0,current=STATUS,paths=len(rows),queries=paths,full_u32=True,
                return_zero_extension_assumed=True,earlier_read_loop_verified_here=False,syscalls_proved=False)


if __name__=='__main__':
    print(json.dumps(prove(Path(sys.argv[1])),sort_keys=True,indent=2))
