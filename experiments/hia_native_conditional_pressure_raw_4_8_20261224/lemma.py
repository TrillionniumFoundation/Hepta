"""Finite separate raw fields/type/row20/header/scope math; not whole machine or admission proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();B=z3.BitVecVal
pos,ln,count,rows,flags=z3.BitVecs('pos name_len physical_count row_count flags',64);valid=z3.And(z3.ULE(pos,65535),z3.ULE(ln,128),z3.ULE(count,16384),z3.ULE(rows,8),z3.ULE(flags,7));word=pos|(ln<<16)|(count<<24)|(rows<<39)|(flags<<45)
r,a,b,c,d,side,op=z3.BitVecs('row a b c d side op',64);lim=z3.And(z3.ULE(r,7),*[z3.ULT(v,r+4) for v in (a,b,c,d)]);cast=2|(a<<3)|(r<<7)|(side<<10);cond=3|(a<<3)|(b<<7)|(r<<11)|((op-7)<<14);row=op|(a<<4)|(b<<8)|(c<<12)|(d<<16);uv=1|(a<<3)
def bv(x,i,n):return z3.LShR(x,i)&((1<<n)-1)
num,ret=z3.BitVecs('num_rows return_slot',64);header=num|(ret<<4);hv=z3.And(z3.UGE(num,4),z3.ULE(num,8),z3.ULT(ret,num+4))
sc,progress,match,sl,mode=z3.BitVecs('scope progress match name_length mode',64);sv=z3.And(z3.ULE(sc,36),z3.ULE(progress,sc),z3.ULE(match,progress),z3.UGE(sl,1),z3.ULE(sl,128),z3.ULE(mode,1));scope=sl|(sc<<8)|(progress<<14)|(match<<20)|(mode<<26)
rid=z3.BitVec('role',64);ri=z3.BitVec('index',64);rv=z3.And(z3.ULE(ri,7),z3.UGE(rid,32),z3.ULE(rid,45));role=rid+16*ri
cases={
 'raw_state_fields_exact':(z3.And(valid,z3.Or(bv(word,0,16)!=pos,bv(word,16,8)!=ln,bv(word,24,15)!=count,bv(word,39,6)!=rows,z3.LShR(word,45)!=flags)),z3.unsat),
 'row_count_no_bleed':(z3.And(valid,z3.ULT(rows,8),z3.Or(bv(word+(1<<39),39,6)!=rows+1,z3.LShR(word+(1<<39),45)!=flags)),z3.unsat),
 'physical_count_no_bleed':(z3.And(valid,z3.ULT(count,16384),bv(word+(1<<24),24,15)!=count+1),z3.unsat),
 'body_role_return200_disjoint_and_fits8':(z3.And(rv,z3.Or(z3.UGE(role,200),z3.UGE(role,256))),z3.unsat),
 'typed_u64_slot4_entry':(z3.And(lim,z3.Or(bv(uv,0,3)!=1,bv(uv,3,4)!=a,z3.LShR(uv,7)!=0)),z3.unsat),
 'typed_i64_cast_slot4_row3_side':(z3.And(lim,z3.ULE(side,1),z3.Or(bv(cast,0,3)!=2,bv(cast,3,4)!=a,bv(cast,7,3)!=r,bv(cast,10,1)!=side,z3.LShR(cast,11)!=0)),z3.unsat),
 'typed_bool_compare_slot4_signed_bit':(z3.And(lim,z3.Or(op==7,op==8),z3.Or(bv(cond,0,3)!=3,bv(cond,3,4)!=a,bv(cond,7,4)!=b,bv(cond,11,3)!=r,bv(cond,14,1)!=op-7,z3.LShR(cond,15)!=0)),z3.unsat),
 'cross_type_never_u64':(z3.And(lim,z3.ULE(side,1),z3.Or(op==7,op==8),z3.Or(bv(cast,0,3)==1,bv(cond,0,3)==1)),z3.unsat),
 'row20_descriptor_exact':(z3.And(lim,z3.UGE(op,1),z3.ULE(op,8),z3.Or(bv(row,0,4)!=op,bv(row,4,4)!=a,bv(row,8,4)!=b,bv(row,12,4)!=c,bv(row,16,4)!=d,z3.LShR(row,20)!=0)),z3.unsat),
 'stream_header_exact':(z3.And(hv,z3.Or(bv(header,0,4)!=num,z3.LShR(header,4)!=ret)),z3.unsat),
 'scope36_exact_fields':(z3.And(sv,z3.Or(bv(scope,0,8)!=sl,bv(scope,8,6)!=sc,bv(scope,14,6)!=progress,bv(scope,20,6)!=match,z3.LShR(scope,26)!=mode)),z3.unsat),
 'scope_progress_increment_no_bleed':(z3.And(sv,z3.ULT(progress,sc),z3.Or(bv(scope+(1<<14),14,6)!=progress+1,z3.LShR(scope+(1<<14),20)!=z3.LShR(scope,20))),z3.unsat),
 'scope_max128_forged_len_refused':(z3.And(sv,z3.UGT(sl,128)),z3.unsat),
 'initial_defective_row_mask68_mutant':(z3.And(valid,rows==1,bv(word,39,6)!=((z3.LShR(word,39))&68)),z3.sat),
 'legacy_return_role100_collides_with_wide_body':(z3.And(rv,role==100),z3.sat),
 'legacy_3bit_slot_truncation':(z3.And(lim,z3.UGE(a,8),bv(row,4,3)!=a),z3.sat),
 'legacy_2bit_row_truncation':(z3.And(lim,z3.UGE(r,4),bv(cast,7,2)!=r),z3.sat),
 'legacy_34scope_excludes36':(z3.And(sv,sc==36,z3.UGT(sc,34)),z3.sat)
}
records={}
for name,(expr,want) in cases.items():
 s=z3.Solver();s.add(expr);raw=s.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;records[name]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':records,'scope':'finite exact fields and explicit scope36 bound only; no whole-machine/admission proof'},sort_keys=True,indent=2)+'\n');print('13 UNSAT 5 SAT')
