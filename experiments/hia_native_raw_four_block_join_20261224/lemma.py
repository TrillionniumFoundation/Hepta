"""Finite descriptor geometry and source role lookup lemmas, not whole source/ISA."""
from pathlib import Path
import json,hashlib,z3,sys
D=Path(sys.argv[1]);D.mkdir();k,a,b,t,ta,tb,f,fa,fb,j,ja,other=z3.BitVecs('kind ca cb top ta tb fop fa fb jop ja other',64)
valid=z3.And(z3.ULE(k,2),*[z3.ULE(v,3) for v in (a,b,ta,tb,fa,fb,ja)],*[z3.ULE(v,6) for v in (t,f,j)],z3.Or(t!=0,tb==0),z3.Or(f!=0,fb==0),z3.Or(j!=0,ja==0))
head=k|(a<<2)|(b<<4);top=(t|(ta<<3)|(tb<<5))<<6;false=(f|(fa<<3)|(fb<<5))<<13;tail=(j<<20)|(ja<<23);d=head|top|false|tail
bv=lambda x,i,n:z3.LShR(x,i)&((1<<n)-1)
pos,ln,count,flags=z3.BitVecs('pos len offset flags',64);sv=z3.And(z3.ULE(pos,65535),z3.ULE(ln,128),z3.ULE(count,16384),z3.ULE(flags,7));st=pos|(ln<<16)|(count<<24)|(flags<<40)
x=z3.BitVecs('m0 m1 m2 m3',64);scope=z3.And(*[z3.Or(v==1,v==2) for v in x]);N=sum(z3.If(v==1,1,0) for v in x);slot=z3.If(x[3]==1,3,z3.If(x[2]==1,2,z3.If(x[1]==1,1,0)))
cases={
 'descriptor25_exact_fields':(z3.And(valid,z3.Or(bv(d,0,2)!=k,bv(d,2,2)!=a,bv(d,4,2)!=b,bv(d,6,3)!=t,bv(d,9,2)!=ta,bv(d,11,2)!=tb,bv(d,13,3)!=f,bv(d,16,2)!=fa,bv(d,18,2)!=fb,bv(d,20,3)!=j,bv(d,23,2)!=ja,z3.LShR(d,25)!=0)),z3.unsat),
 'disjoint_descriptor_components':(z3.And(valid,z3.Or(head&top!=0,head&false!=0,head&tail!=0,top&false!=0,top&tail!=0,false&tail!=0)),z3.unsat),
 'identity_arm_canonical_second_slot':(z3.And(valid,z3.Or(z3.And(t==0,tb!=0),z3.And(f==0,fb!=0))),z3.unsat),
 'identity_join_canonical_carry':(z3.And(valid,j==0,ja!=0),z3.unsat),
 'same_carry_refuses_distinct':(z3.And(valid,other==ja,other!=ja),z3.unsat),
 'raw_state_exact_fields':(z3.And(sv,z3.Or(bv(st,0,16)!=pos,bv(st,16,8)!=ln,bv(st,24,16)!=count,z3.LShR(st,40)!=flags)),z3.unsat),
 'raw_increment_no_field_bleed':(z3.And(sv,z3.ULT(count,16384),z3.Or(bv(st+(1<<24),24,16)!=count+1,z3.LShR(st+(1<<24),40)!=flags)),z3.unsat),
 'exact_single_slot_matching':(z3.And(scope,N==1,z3.Or(*[z3.And(slot==i,v!=1) for i,v in enumerate(x)])),z3.unsat),
 'no_match_is_not_slot':(z3.And(scope,N==0,z3.Or(*[v==1 for v in x])),z3.unsat),
 'mutant_legacy20_truncates_join':(z3.And(valid,j!=0,bv(d,0,20)!=d),z3.sat),
 'mutant_accept_distinct_carry':(z3.And(valid,z3.ULE(other,3),other!=ja),z3.sat),
 'mutant_first_match_duplicates':(z3.And(scope,N>1),z3.sat)
}
r={}
for nm,(formula,want) in cases.items():
 s=z3.Solver();s.set(timeout=10000);s.add(formula);raw=s.to_smt2().encode();(D/(nm+'.smt2')).write_bytes(raw);x=s.check();assert x==want,(nm,x);r[nm]={'result':str(x),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if x==z3.sat else None}
(D/'lemma.json').write_text(json.dumps({'scope':'finite state/descriptor/slot field geometry only','solver':z3.get_version_string(),'queries':r},sort_keys=True,indent=2)+'\n');print('9 UNSAT 3 SAT')
