"""Independent bounded native fold request/order, match/duplicate and finish arithmetic."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();n,p,m,res,mode=z3.Ints('count progress matched pair_result mode')
rows=[(k,j,i+1,r+1) for k in range(1,6) for j,(i,r) in enumerate([(i,r) for i in range(k) for r in range(i+1,k)]+[(i,5) for i in range(k)])]
def table(values,initial=0):
 out=z3.IntVal(initial)
 for k,j,v in values:out=z3.If(z3.And(n==k,p==j),v,out)
 return out
l=table([(k,j,i) for k,j,i,r in rows]);r=table([(k,j,r) for k,j,i,r in rows])
total=z3.Sum([z3.If(n==k,k*(k+1)//2,0) for k in range(6)]);pre=z3.Sum([z3.If(n==k,k*(k-1)//2,0) for k in range(6)])
shape=z3.And(n>=0,n<=5,p>=0,p<=total,m>=0,m<=n,z3.Or(m==0,z3.And(p>pre,m<=p-pre)))
active=z3.And(shape,p<total)
candidate=r==6
allow=z3.And(active,z3.Or(res==2,z3.And(res==1,candidate,m==0)))
newm=z3.If(z3.And(res==1,candidate),l,m);newp=p+1
nextshape=z3.And(newp>=0,newp<=total,newm>=0,newm<=n,z3.Or(newm==0,z3.And(newp>pre,newm<=newp-pre)))
finish=z3.If(mode==1,m,z3.If(z3.And(m==0,n<5),n+1,0))
cases={
 'active_request_exact_domain':(z3.And(active,z3.Or(l<1,l>n,z3.And(r!=6,z3.Or(r<=l,r>n)),z3.And(p<pre,r==6),z3.And(p>=pre,r!=6))),z3.unsat),
 'complete_no_request':(z3.And(shape,p==total,z3.Or(l!=0,r!=0)),z3.unsat),
 'candidate_requests_exact_ordinal':(z3.And(active,p>=pre,l!=p-pre+1),z3.unsat),
 'allowed_transition_progress_invariant':(z3.And(allow,z3.Not(nextshape)),z3.unsat),
 'scope_duplicate_refuses':(z3.And(active,p<pre,res==1,allow),z3.unsat),
 'second_candidate_match_refuses':(z3.And(active,p>=pre,res==1,m>0,allow),z3.unsat),
 'recorded_match_is_actual_candidate_slot':(z3.And(allow,res==1,newm!=l),z3.unsat),
 'unequal_preserves_match':(z3.And(allow,res==2,newm!=m),z3.unsat),
 'resolve_only_visible_slot_or_unknown':(z3.And(shape,p==total,mode==1,z3.Or(finish<0,finish>n)),z3.unsat),
 'define_only_fresh_available_ordinal':(z3.And(shape,p==total,mode==0,finish!=z3.If(z3.And(m==0,n<5),n+1,0)),z3.unsat),
 'mutation_accept_duplicate_scope':(z3.And(active,p<pre,res==1),z3.sat),
 'mutation_allow_second_match':(z3.And(active,p>=pre,res==1,m>0),z3.sat),
 'mutation_unseen_slot':(z3.And(n==5,p==pre+1,m==5),z3.sat)
};rows_out={}
for k,(e,want) in cases.items():
 s=z3.Solver();s.add(e);raw=s.to_smt2().encode();(H/(k+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;rows_out[k]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows_out,'scope':'finite ordered comparison and slot-fold state arithmetic only; no authenticated source history or whole-machine proof'},sort_keys=True,indent=2)+'\n')
print('10 UNSAT 3 SAT')
