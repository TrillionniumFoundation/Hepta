"""Bounded native raw/role/lookup/11-bit descriptor bitfield arithmetic, not whole-machine proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();B=z3.BitVecVal
pos,ln,count,rows,flags=z3.BitVecs('pos name_length physical_count operation_count flags',64)
valid=z3.And(z3.ULE(pos,65535),z3.ULE(ln,128),z3.ULE(count,8192),z3.ULE(rows,8),z3.ULE(flags,7));word=pos|(ln<<16)|(count<<24)|(rows<<38)|(flags<<42)
rid,kind,st,en,op=z3.BitVecs('role kind start end opcode',64);evvalid=z3.And(z3.UGE(rid,1),z3.ULE(rid,34),z3.Or(kind==1,kind==2),z3.ULT(st,en),z3.ULE(en,8192),z3.ULE(op,6));ev=rid|(kind<<8)|(st<<16)|(en<<32)|(op<<48)
p,n,m,v=z3.Ints('progress count matched pair_result');shape=z3.And(n>=0,n<=10,p>=0,p<=n,m>=0,m<=p);active=z3.And(shape,p<n);allow=z3.And(active,z3.Or(v==2,z3.And(v==1,m==0)));nextm=z3.If(v==1,p+1,m)
cases={
 'raw_state_fields_roundtrip':(z3.And(valid,z3.Or((word&65535)!=pos,(z3.LShR(word,16)&255)!=ln,(z3.LShR(word,24)&16383)!=count,(z3.LShR(word,38)&15)!=rows,z3.LShR(word,42)!=flags)),z3.unsat),
 'physical_count_increment_safe':(z3.And(valid,z3.ULT(count,8192),z3.Or((z3.LShR(word+(1<<24),24)&16383)!=count+1,((word+(1<<24))&((1<<24)-1))!=(word&((1<<24)-1)))),z3.unsat),
 'raw_role_op_event_fields':(z3.And(evvalid,z3.Or((ev&255)!=rid,(z3.LShR(ev,8)&255)!=kind,(z3.LShR(ev,16)&65535)!=st,(z3.LShR(ev,32)&65535)!=en,z3.LShR(ev,48)!=op)),z3.unsat),
 'lookup_progress_match_visibility':(z3.And(allow,z3.Or(p+1>n,nextm<0,nextm>p+1)),z3.unsat),
 'lookup_duplicate_match_refuses':(z3.And(active,m>0,v==1,allow),z3.unsat),
 'mutation_count_13bit_truncates_exactcap':(z3.And(valid,count==8192,(z3.LShR(word,24)&8191)!=count),z3.sat),
 'mutation_role_low5_truncation':(z3.And(evvalid,rid>31,(ev&31)!=rid),z3.sat)
}
for width in range(1,9):
 ret=z3.BitVec('ret'+str(width),64);r=[z3.BitVec(f'r{width}_{i}',64) for i in range(width)];scope=z3.And(z3.ULE(ret,width+1),*[z3.And(z3.UGE(x&7,1),z3.ULE(x&7,6),z3.ULT(z3.LShR(x,3)&15,i+2),z3.ULT(z3.LShR(x,7)&15,i+2),z3.ULE(x,2047)) for i,x in enumerate(r)])
 lo=B(width,64)|(ret<<4);hi=B(0,64)
 for i,x in enumerate(r):
  if i<5:lo=lo|(x<<(8+11*i))
  else:hi=hi|(x<<(11*(i-5)))
 check=[(lo&15)!=width,(z3.LShR(lo,4)&15)!=ret]
 check += [((z3.LShR(lo,8+11*i) if i<5 else z3.LShR(hi,11*(i-5)))&2047)!=x for i,x in enumerate(r)]
 check+=[z3.LShR(lo,8+11*min(width,5))!=0,z3.LShR(hi,11*max(0,width-5))!=0]
 cases[f'descriptor_{width}_rows_roundtrip_unused_zero']=(z3.And(scope,z3.Or(*check)),z3.unsat)
r=z3.BitVec('mutated_row',64);cases['mutation_row_10bit_truncation']=(z3.And(z3.UGT(r,1023),z3.ULE(r,2047),(r&1023)!=r),z3.sat)
records={}
for k,(expr,want) in cases.items():
 s=z3.Solver();s.add(expr);raw=s.to_smt2().encode();(H/(k+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;records[k]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':records,'scope':'finite scalar state and event fields, visible lookup and exact 11-bit descriptor packing only; no machine/admission proof'},sort_keys=True,indent=2)+'\n')
print('13 UNSAT 3 SAT')
