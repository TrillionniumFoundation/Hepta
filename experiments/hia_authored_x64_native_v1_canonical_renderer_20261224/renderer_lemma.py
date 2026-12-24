"""Independent bounded canonical projection index arithmetic, not whole-machine proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();c,q=z3.Ints('digits selector');ix=q-1;n=486+c;p=ix<186;d=z3.And(ix>=186,ix<186+c);s=ix>=186+c;bound=z3.And(c>=1,c<=10,q>=1,q<=n)
cases={
 'prefix_bound':(z3.And(bound,p,z3.Or(ix<0,ix>=186)),z3.unsat),
 'decimal_bound':(z3.And(bound,d,z3.Or(ix-186<0,ix-186>=c)),z3.unsat),
 'suffix_bound':(z3.And(bound,s,z3.Or(ix-c<186,ix-c>=486)),z3.unsat),
 'exact_disjoint_exhaustive':(z3.And(bound,z3.Sum([z3.If(x,1,0) for x in (p,d,s)])!=1),z3.unsat),
 'length_cap':(z3.And(c>=1,c<=10,z3.Or(n<487,n>496)),z3.unsat),
 'actual_last_fixed_byte':(z3.And(c>=1,c<=10,q==n,ix-c!=485),z3.unsat),
 'mutation_decimal_overlap':(z3.And(bound,ix<=186,d),z3.sat),
 'mutation_suffix_omits_shift':(z3.And(bound,s,ix>=486),z3.sat),
 'mutation_last_inclusive':(z3.And(c>=1,c<=10,q==n+1,ix-c>=486),z3.sat)
};rows={}
for name,(expr,want) in cases.items():
 solver=z3.Solver();solver.add(expr);raw=solver.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);got=solver.check();assert got==want
 rows[name]={'result':str(got),'query_sha256':hashlib.sha256(raw).hexdigest(),'model':str(solver.model()) if got==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'index partition and bounds only; source decimal primitive prior #1670; not whole emitted renderer proof'},sort_keys=True,indent=2)+'\n')
print('native canonical index independent lemma',len(rows),'6 UNSAT 3 SAT')
