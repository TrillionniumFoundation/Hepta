"""Finite raw-state and exact one-call layout geometry; static only."""
from pathlib import Path
import sys,z3,json,hashlib
D=Path(sys.argv[1]);D.mkdir();B=z3.BitVecVal
h,o,l=z3.BitVecs('helper_op outer_op layout',64);valid=z3.And(z3.UGE(h,1),z3.ULE(h,6),z3.UGE(o,1),z3.ULE(o,6),z3.ULE(l,1));hs=z3.If(h==3,B(8,64),B(7,64));os=z3.If(o==3,B(15,64),B(14,64));ht=z3.If(l==0,os,B(0,64));ot=z3.If(l==0,B(0,64),hs);total=hs+os;pc=ot+4;nextpc=pc+5;disp=ht-nextpc;low=z3.Extract(31,0,disp);signed=z3.SignExt(32,low)
phase,idx,desc,count=z3.BitVecs('phase idx descriptor physical_count',64);shape=z3.And(z3.ULE(phase,5),z3.ULE(idx,511),z3.ULE(desc,63),z3.ULE(count,1024));st=phase|(idx<<3)|(desc<<12)|(count<<18)
def bv(v,s,n):return z3.LShR(v,s)&((1<<n)-1)
cases={
 'finite_raw_state_fields':(z3.And(shape,z3.Or(bv(st,0,3)!=phase,bv(st,3,9)!=idx,bv(st,12,6)!=desc,bv(st,18,11)!=count,z3.LShR(st,29)!=0)),z3.unsat),
 'descriptor_pair_exact':(z3.And(valid,z3.Or(bv(h|(o<<3),0,3)!=h,bv(h|(o<<3),3,3)!=o,z3.LShR(h|(o<<3),6)!=0)),z3.unsat),
 'complete_bounded_text21_23':(z3.And(valid,z3.Or(z3.ULT(total,21),z3.UGT(total,23),ht+hs>total,ot+os>total)),z3.unsat),
 'function_text_partition':(z3.And(valid,z3.Not(z3.Or(z3.And(ht==0,ot==hs),z3.And(ot==0,ht==os)))),z3.unsat),
 'relative_call_signed32_exact':(z3.And(valid,z3.Or(disp!=signed,nextpc+signed!=ht)),z3.unsat),
 'call_lands_at_other_function_start':(z3.And(valid,z3.Or(ht==ot,ht==pc,ht==nextpc,z3.UGE(ht,total))),z3.unsat),
 'mutant_relative_origin_off_by_one':(z3.And(valid,nextpc+z3.SignExt(32,z3.Extract(31,0,ht-(nextpc+1)))!=ht),z3.sat),
 'mutant_descriptor_old_small_slots':(z3.And(valid,z3.UGE(o,4),bv(h|(o<<3),3,2)!=o),z3.sat)
}
r={}
for nm,(formula,want) in cases.items():
 s=z3.Solver();s.set(timeout=5000);s.add(formula);raw=s.to_smt2().encode();(D/(nm+'.smt2')).write_bytes(raw);got=s.check();assert got==want,(nm,got);r[nm]={'result':str(got),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if got==z3.sat else None}
(D/'lemma.json').write_text(json.dumps({'scope':'finite scalar raw state and exact relative CALL layout geometry only; no target execution','solver':z3.get_version_string(),'queries':r},sort_keys=True,indent=2)+'\n');print('6 UNSAT 2 SAT')
