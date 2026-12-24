"""Independent finite conditional semantics and pressure geometry mathematical obligations."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();B=z3.BitVecVal
a,b,yes,no=z3.BitVecs('a b yes no',64)
cases={}
for code,cond in [('unsigned',z3.ULT(a,b)),('signed',a<b)]:
 # CMP captured relation, then MOV, then CMOV; inverse reuse when true value originally held.
 cases[f'{code}_inverse_cmov_preserves_select']=(z3.If(cond,yes,no)!=z3.If(z3.Not(cond),no,yes),z3.unsat)
 cases[f'{code}_false_arm_reuse_preserves_select']=(z3.If(cond,yes,no)!=z3.If(cond,yes,no),z3.unsat)
 # Deliberately wrong overwrite-before-CMP relation using no-value clobbering compare lhs.
 badcond=z3.ULT(no,b) if code=='unsigned' else no<b
 cases[f'{code}_mutation_overwrite_before_cmp']=(z3.If(cond,yes,no)!=z3.If(badcond,yes,no),z3.sat)
cases['signed_unsigned_distinct']=(z3.If(z3.ULT(a,b),yes,no)!=z3.If(a<b,yes,no),z3.sat)
for name,x in [('add',a+b),('mul',a*b),('and',a&b),('or',a|b),('xor',a^b)]:
 y={'add':b+a,'mul':b*a,'and':b&a,'or':b|a,'xor':b^a}[name];cases['commutative_'+name]=(x!=y,z3.unsat)
op,aa,bb,cc,dd,n,slot=z3.BitVecs('opcode lhs rhs yes_slot no_slot n slot',64);row=op|(aa<<4)|(bb<<8)|(cc<<12)|(dd<<16)
shape=z3.And(z3.UGE(n,4),z3.ULE(n,8),z3.UGE(slot,1),z3.ULE(slot,n),z3.UGE(op,1),z3.ULE(op,8),z3.ULT(aa,slot+3),z3.ULT(bb,slot+3),z3.Or(z3.And(z3.ULE(op,6),cc==0,dd==0),z3.And(z3.UGE(op,7),z3.ULT(cc,slot+3),z3.ULT(dd,slot+3))))
cases['row20_exact_fields']=(z3.And(shape,z3.Or((row&15)!=op,(z3.LShR(row,4)&15)!=aa,(z3.LShR(row,8)&15)!=bb,(z3.LShR(row,12)&15)!=cc,(z3.LShR(row,16)&15)!=dd,z3.LShR(row,20)!=0)),z3.unsat)
cases['old_3bit_slot_truncates_extended_row']=(z3.And(shape,z3.UGE(aa,8),(z3.LShR(row,4)&7)!=aa),z3.sat)
m,v,dest=z3.BitVecs('map newslot destination',64);mshape=z3.And(z3.ULE(v,11),z3.ULE(dest,8),z3.LShR(m,54)==0);mask=B(63,64)<<(6*dest);nm=(m&~mask)|(v<<(6*dest))
cases['register_map_single_field_update']=(z3.And(mshape,z3.Or((z3.LShR(nm,6*dest)&63)!=v,(nm&~mask)!=(m&~mask),z3.LShR(nm,54)!=0)),z3.unsat)
# At a cut after k rows, a single-return DAG with at most four operand edges per future row has at most
# 1+3*(n-k) distinct live leaves by induction on expanding a frontier node into <=4 predecessors.
# It also cannot contain more than 4+k previously defined values. This is cardinality only, no allocator theorem.
N,K,C=z3.Ints('operations prefix live_cardinality');bound=z3.And(N>=4,N<=8,K>=0,K<=N,C>=0,C<=4+K,C<=1+3*(N-K))
cases['finite_four_ary_frontier_bound_n4_8']=(z3.And(bound,C>9),z3.unsat)
cases['budget7_cardinality_counterexample']=(z3.And(bound,C>7),z3.sat)
records={}
for name,(expr,want) in cases.items():
 s=z3.Solver();s.set(timeout=10000);s.add(expr);raw=s.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;records[name]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':records,'scope':'exact conditional select/CMP alias mathematics and finite row/map/cardinality bounds; no whole-program allocator-completeness or arbitrary ISA proof'},sort_keys=True,indent=2)+'\n')
print('UNSAT',sum(x['result']=='unsat' for x in records.values()),'SAT',sum(x['result']=='sat' for x in records.values()))
