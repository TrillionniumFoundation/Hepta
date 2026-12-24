"""Finite exact type/row/descriptor field arithmetic only; no whole machine/admission proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();B=z3.BitVecVal
pos,ln,count,rows,flags=z3.BitVecs('pos name_length count rows flags',64);valid=z3.And(z3.ULE(pos,65535),z3.ULE(ln,128),z3.ULE(count,8192),z3.ULE(rows,3),z3.ULE(flags,7));word=pos|(ln<<16)|(count<<24)|(rows<<39)|(flags<<45)
r,a,b,c,d,side,op=z3.BitVecs('row a b c d side op',64);lim=z3.And(z3.ULE(r,2),*[z3.ULT(v,r+4) for v in (a,b,c,d)]);cast=2|(a<<3)|(r<<6)|(side<<8);cond=3|(a<<3)|(b<<6)|(r<<9)|((op-7)<<11);row=op|(a<<4)|(b<<7)|(c<<10)|(d<<13);uv=1|(a<<3)
def bv(x,i,n):return z3.LShR(x,i)&((1<<n)-1)
cases={
 'raw_state_fields':(z3.And(valid,z3.Or(bv(word,0,16)!=pos,bv(word,16,8)!=ln,bv(word,24,15)!=count,bv(word,39,6)!=rows,z3.LShR(word,45)!=flags)),z3.unsat),
 'row_count_no_bleed':(z3.And(valid,z3.ULT(rows,3),z3.Or(bv(word+(1<<39),39,6)!=rows+1,z3.LShR(word+(1<<39),45)!=flags)),z3.unsat),
 'typed_uint64_entry':(z3.And(lim,z3.Or(bv(uv,0,3)!=1,bv(uv,3,3)!=a,z3.LShR(uv,6)!=0)),z3.unsat),
 'signed_cast_exact_row_side_value':(z3.And(lim,z3.ULE(side,1),z3.Or(bv(cast,0,3)!=2,bv(cast,3,3)!=a,bv(cast,6,2)!=r,bv(cast,8,1)!=side,z3.LShR(cast,9)!=0)),z3.unsat),
 'compare_bool_distinct_signed_bit':(z3.And(lim,z3.Or(op==7,op==8),z3.Or(bv(cond,0,3)!=3,bv(cond,3,3)!=a,bv(cond,6,3)!=b,bv(cond,9,2)!=r,bv(cond,11,1)!=op-7,z3.LShR(cond,12)!=0)),z3.unsat),
 'cross_type_temporaries_never_uint64':(z3.And(lim,z3.ULE(side,1),z3.Or(op==7,op==8),z3.Or(bv(cast,0,3)==1,bv(cond,0,3)==1)),z3.unsat),
 'typed_row_16bit_descriptor':(z3.And(lim,z3.UGE(op,1),z3.ULE(op,8),z3.Or(bv(row,0,4)!=op,bv(row,4,3)!=a,bv(row,7,3)!=b,bv(row,10,3)!=c,bv(row,13,3)!=d,z3.LShR(row,16)!=0)),z3.unsat),
 'mutation_cast_side_swap_changes_binding':(z3.And(lim,side==1,bv(cast,8,1)!=0),z3.sat),
 'mutation_compare_sign_bit_lost':(z3.And(lim,op==8,bv(cond,11,1)!=(bv(cond&2047,11,1))),z3.sat),
 'mutation_old_2bit_slot_truncates_prior_value':(z3.And(lim,z3.UGE(a,4),bv(row,4,2)!=a),z3.sat)
}
for n in (1,2,3):
 ret=z3.BitVec('ret'+str(n),64);rs=[z3.BitVec(f'r{n}_{i}',64) for i in range(n)];shape=z3.And(z3.ULE(ret,n+3),*[z3.ULE(q,65535) for q in rs]);desc=B(n,64)|(ret<<2)
 for i,q in enumerate(rs):desc=desc|(q<<(5+16*i))
 bad=[bv(desc,0,2)!=n,bv(desc,2,3)!=ret,z3.LShR(desc,5+16*n)!=0]+[bv(desc,5+16*i,16)!=q for i,q in enumerate(rs)]
 cases[f'exact_{n}_packed_rows_unused_zero']=(z3.And(shape,z3.Or(*bad)),z3.unsat)
records={}
for name,(expr,want) in cases.items():
 s=z3.Solver();s.add(expr);raw=s.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;records[name]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':records,'scope':'raw state, typed u64/i64/bool encoding, exact compare modes and packed 1–3 rows; no whole-machine or source admission proof'},sort_keys=True,indent=2)+'\n')
print('10 UNSAT 3 SAT')
