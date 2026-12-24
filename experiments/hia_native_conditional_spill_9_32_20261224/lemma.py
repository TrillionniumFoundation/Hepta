"""Finite spill-map and frame arithmetic lemmas; unchanged original 10s proof bound."""
from pathlib import Path
import json,hashlib,sys,z3
D=Path(sys.argv[1]);D.mkdir();B=z3.BitVecVal
n,slot,v,w,home,after,dest=z3.BitVecs('n slot v w home after dest',64);out=slot+3
regs=z3.BitVecs('r0 r1 r2 r3 r4 r5',64);sent=B(63,64)
shape=z3.And(z3.UGE(n,9),z3.ULE(n,32),z3.UGE(slot,1),z3.ULE(slot,n),z3.ULE(dest,5),z3.LShR(home,out)==0,z3.LShR(after,out+1)==0,*[z3.Or(x==sent,z3.ULT(x,out)) for x in regs],*[z3.Or(regs[i]==sent,regs[j]==sent,regs[i]!=regs[j]) for i in range(6) for j in range(i)])
def bit(m,k):return z3.LShR(m,k)&1==1
def present(rs,x):return z3.Or(*[r==x for r in rs])
victim=z3.If(dest==0,regs[0],z3.If(dest==1,regs[1],z3.If(dest==2,regs[2],z3.If(dest==3,regs[3],z3.If(dest==4,regs[4],regs[5])))))
spill=z3.And(victim!=sent,bit(after,victim),z3.Not(bit(home,victim)))
nh=z3.If(spill,home|(B(1,64)<<victim),home)
nm=[z3.If(dest==i,out,x) for i,x in enumerate(regs)]
frame=z3.LShR(n+5,1)*16
oldlive=z3.And(z3.ULT(v,out),bit(after,v),z3.Or(present(regs,v),bit(home,v)))
phys=z3.And(z3.UGE(n,9),z3.ULE(n,32),z3.ULT(v,n+4))
cases={
'frame_original_bounds':(z3.And(z3.UGE(n,9),z3.ULE(n,32),z3.Or(frame%16!=0,z3.UGT(8*(n+4),frame),z3.UGT(frame,288))),z3.unsat),
'every_slot_distinct_fixed_frame':(z3.And(phys,z3.Or(z3.UGT(v*8+8,frame),(v*8)%8!=0,z3.And(z3.ULT(w,n+4),v!=w,v*8==w*8))),z3.unsat),
'live_victim_store_valid_frame':(z3.And(shape,spill,z3.Or(z3.UGE(victim,out),z3.UGT(victim*8+8,frame),bit(home,victim))),z3.unsat),
'home_never_loses_preexisting_definition':(z3.And(shape,(nh&home)!=home),z3.unsat),
'home_only_prior_slots':(z3.And(shape,z3.LShR(nh,out)!=0),z3.unsat),
'new_map_unique_including_out':(z3.And(shape,z3.Or(z3.Not(present(nm,out)),*[z3.And(nm[i]!=sent,nm[j]!=sent,nm[i]==nm[j]) for i in range(6) for j in range(i)])),z3.unsat),
'coverage_conserved_live_prior':(z3.And(shape,oldlive,z3.Not(z3.Or(present(nm,v),bit(nh,v)))),z3.unsat),
'output_covered_in_persistent_reg':(z3.And(shape,z3.Not(present(nm,out))),z3.unsat),
'read_missing_register_must_have_defined_home':(z3.And(shape,z3.ULT(v,out),z3.Or(present(regs,v),bit(home,v)),z3.Not(present(regs,v)),z3.Not(bit(home,v))),z3.unsat),
'old_home_valid_read_within_frame':(z3.And(shape,z3.ULT(v,out),bit(home,v),z3.UGT(v*8+8,frame)),z3.unsat),
'mutant_drop_live_victim_store':(z3.And(shape,oldlive,v==victim,spill,z3.Not(present(nm,v)),z3.Not(bit(home,v))),z3.sat),
'mutant_home_mask_aliases_out':(z3.And(shape,z3.LShR(home|(B(1,64)<<out),out)!=0),z3.sat),
'mutant_undersized_frame':(z3.And(phys,v==n+3,z3.UGT(v*8+8,frame-16)),z3.sat),
}
result={}
for name,(formula,want) in cases.items():
 s=z3.Solver();s.set(timeout=10000);s.add(formula);raw=s.to_smt2().encode();(D/(name+'.smt2')).write_bytes(raw);got=s.check();assert got==want,(name,got);result[name]={'result':str(got),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if got==z3.sat else None}
(D/'lemma.json').write_text(json.dumps({'queries':result,'solver':z3.get_version_string(),'scope':'finite fixed-size frame and spill-map transition abstractions, not whole machine or general admission'},sort_keys=True,indent=2)+'\n');print('10 UNSAT 3 SAT')
