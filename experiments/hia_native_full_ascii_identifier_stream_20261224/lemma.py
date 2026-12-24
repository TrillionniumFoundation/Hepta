"""Independent finite stream lexical/equality transition invariants, not whole-machine proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir()
l,r,a,b=z3.Ints('left_count right_count left_byte right_byte');le,re,m=z3.Bools('left_end right_end mismatch')
def asciiok(x,first):return z3.Or(z3.And(x>=65,x<=90),z3.And(x>=97,x<=122),x==95,z3.And(z3.Not(first),x>=48,x<=57))
def side(x,count,ended):return z3.If(ended,x==256,z3.If(x==256,count>0,z3.And(count<128,asciiok(x,count==0))))
shape=z3.And(l>=0,l<=128,r>=0,r<=128,z3.Implies(le,l>0),z3.Implies(re,r>0),z3.Or(m,z3.And(l==r,le==re)))
valid=z3.And(shape,z3.Not(z3.And(le,re)),side(a,l,le),side(b,r,re))
ll=l+z3.If(a==256,0,1);rr=r+z3.If(b==256,0,1);lle=z3.Or(le,a==256);rre=z3.Or(re,b==256);mm=z3.Or(m,a!=b)
nextshape=z3.And(ll>=0,ll<=128,rr>=0,rr<=128,z3.Implies(lle,ll>0),z3.Implies(rre,rr>0),z3.Or(mm,z3.And(ll==rr,lle==rre)))
cases={
 'pair_next_invariant':(z3.And(valid,z3.Not(nextshape)),z3.unsat),
 'left_ended_never_restarts':(z3.And(valid,le,z3.Or(a!=256,ll!=l,z3.Not(lle))),z3.unsat),
 'right_ended_never_restarts':(z3.And(valid,re,z3.Or(b!=256,rr!=r,z3.Not(rre))),z3.unsat),
 'mismatch_monotone':(z3.And(valid,m,z3.Not(mm)),z3.unsat),
 'different_actual_byte_sets_mismatch':(z3.And(valid,a!=b,z3.Not(mm)),z3.unsat),
 'equal_actual_byte_preserves_no_mismatch':(z3.And(valid,z3.Not(m),a==b,mm),z3.unsat),
 'equal_completed_count_nonempty':(z3.And(nextshape,lle,rre,z3.Not(mm),z3.Or(ll!=rr,ll<=0,rr<=0)),z3.unsat),
 'lexical_cap_and_first_char':(z3.And(l>=0,l<128,asciiok(a,l==0),z3.Or(l+1>128,z3.And(l==0,a>=48,a<=57))),z3.unsat),
 'mutation_mismatch_reset':(z3.And(valid,m,a==b,z3.Not(a!=b)),z3.sat),
 'mutation_cap129':(z3.And(l==128,asciiok(a,z3.BoolVal(False)),l+1>128),z3.sat),
 'mutation_ended_restart':(z3.And(shape,le,a==65,l<128),z3.sat)
};rows={}
for k,(e,want) in cases.items():
 s=z3.Solver();s.add(e);raw=s.to_smt2().encode();(H/(k+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;rows[k]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'finite scalar transition invariants and mismatch monotonicity, no machine/host-state authority proof'},sort_keys=True,indent=2)+'\n')
print('8 UNSAT,3 SAT')
