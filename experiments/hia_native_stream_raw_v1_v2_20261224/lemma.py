"""Finite raw state/event fields, exact 34-slot lookup and exported stream row/header math; not whole-machine proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();B=z3.BitVecVal
pos,ln,count,rows,flags=z3.BitVecs('pos name_length physical_count operation_count flags',64)
valid=z3.And(z3.ULE(pos,65535),z3.ULE(ln,128),z3.ULE(count,16384),z3.ULE(rows,32),z3.ULE(flags,7));word=pos|(ln<<16)|(count<<24)|(rows<<39)|(flags<<45)
rid,kind,st,en,op=z3.BitVecs('role kind start end opcode',64);evvalid=z3.And(z3.UGE(rid,1),z3.ULE(rid,106),z3.Or(kind==1,kind==2),z3.ULT(st,en),z3.ULE(en,16384),z3.ULE(op,6));ev=rid|(kind<<8)|(st<<16)|(en<<32)|(op<<48)
p,n,m,v=z3.Ints('progress count matched pair_result');shape=z3.And(n>=0,n<=34,p>=0,p<=n,m>=0,m<=p);active=z3.And(shape,p<n);allow=z3.And(active,z3.Or(v==2,z3.And(v==1,m==0)));nextm=z3.If(v==1,p+1,m)
c,progress,match,mode,ln2=z3.BitVecs('scope_count scope_progress scope_match scope_mode scope_name_len',64);scvalid=z3.And(z3.ULE(c,34),z3.ULE(progress,c),z3.ULE(match,progress),z3.ULE(mode,1),z3.UGE(ln2,1),z3.ULE(ln2,128));sc=ln2|(c<<8)|(progress<<14)|(match<<20)|(mode<<26)
idx,o,a,b=z3.BitVecs('index opcode lhs_1based rhs_1based',64);rvalid=z3.And(z3.ULE(idx,31),z3.UGE(o,1),z3.ULE(o,6),z3.UGE(a,1),z3.ULE(a,idx+2),z3.UGE(b,1),z3.ULE(b,idx+2));r=o|((a-1)<<3)|((b-1)<<9)
num,ret=z3.BitVecs('num_ops return_1based',64);hvalid=z3.And(z3.UGE(num,1),z3.ULE(num,32),z3.UGE(ret,1),z3.ULE(ret,num+2));head=num|((ret-1)<<6)
cases={
 'raw_state_fields_roundtrip':(z3.And(valid,z3.Or((word&65535)!=pos,(z3.LShR(word,16)&255)!=ln,(z3.LShR(word,24)&32767)!=count,(z3.LShR(word,39)&63)!=rows,z3.LShR(word,45)!=flags)),z3.unsat),
 'physical_count_increment_safe':(z3.And(valid,z3.ULT(count,16384),z3.Or((z3.LShR(word+(1<<24),24)&32767)!=count+1,((word+(1<<24))&((1<<24)-1))!=(word&((1<<24)-1)))),z3.unsat),
 'row_count_increment_safe':(z3.And(valid,z3.ULT(rows,32),z3.Or((z3.LShR(word+(1<<39),39)&63)!=rows+1,z3.LShR(word+(1<<39),45)!=flags)),z3.unsat),
 'raw_role_op_event_fields':(z3.And(evvalid,z3.Or((ev&255)!=rid,(z3.LShR(ev,8)&255)!=kind,(z3.LShR(ev,16)&65535)!=st,(z3.LShR(ev,32)&65535)!=en,z3.LShR(ev,48)!=op)),z3.unsat),
 'lookup_progress_match_visibility':(z3.And(allow,z3.Or(p+1>n,nextm<0,nextm>p+1)),z3.unsat),
 'lookup_duplicate_match_refuses':(z3.And(active,m>0,v==1,allow),z3.unsat),
 'lookup_exact_fields':(z3.And(scvalid,z3.Or((sc&255)!=ln2,(z3.LShR(sc,8)&63)!=c,(z3.LShR(sc,14)&63)!=progress,(z3.LShR(sc,20)&63)!=match,z3.LShR(sc,26)!=mode)),z3.unsat),
 'lookup_increment_no_bleed':(z3.And(scvalid,z3.ULT(progress,c),z3.Or((z3.LShR(sc+(1<<14),14)&63)!=progress+1,z3.LShR(sc+(1<<14),20)!=z3.LShR(sc,20))),z3.unsat),
 'row_15bit_descriptor_exact':(z3.And(rvalid,z3.Or(r==0,z3.UGT(r,32767),(r&7)!=o,(z3.LShR(r,3)&63)!=a-1,(z3.LShR(r,9)&63)!=b-1)),z3.unsat),
 'stream_header_exact':(z3.And(hvalid,z3.Or(head==0,(head&63)!=num,z3.LShR(head,6)!=ret-1)),z3.unsat),
 'mutation_row_slot_old_4bit_truncation':(z3.And(rvalid,z3.UGT(b,16),(z3.LShR(r,9)&15)!=b-1),z3.sat),
 'mutation_count_old_14bit_truncates_cap':(z3.And(valid,count==16384,(z3.LShR(word,24)&16383)!=count),z3.sat),
 'mutation_role_low6_truncation':(z3.And(evvalid,rid>63,(ev&63)!=rid),z3.sat),
 'forged_length_over_exact_128_refused':(z3.And(z3.UGT(ln2,128),z3.ULE(ln2,255),scvalid),z3.unsat),
 'mutation_legacy_chars512_admits_forged_length':(z3.And(z3.UGT(ln2,128),z3.ULE(ln2,255),z3.ULE(ln2,512)),z3.sat),
 'mutation_lookup_old_4bit_truncation':(z3.And(scvalid,z3.UGT(c,15),(z3.LShR(sc,8)&15)!=c),z3.sat)
}
records={}
for name,(expr,want) in cases.items():
 s=z3.Solver();s.add(expr);raw=s.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;records[name]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':records,'scope':'finite scalar raw/role/lookup state, 15-bit stream row and return/count framing arithmetic; no machine/admission proof'},sort_keys=True,indent=2)+'\n')
print('11 UNSAT 5 SAT')
