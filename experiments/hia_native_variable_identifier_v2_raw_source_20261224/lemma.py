"""Independent bounded raw state packing, identifier cap, decimal accumulation and event wire arithmetic."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir()
p,v,c=z3.BitVecs('progress value count',64);valid=z3.And(z3.ULE(p,65535),z3.ULE(v,(1<<31)-1),z3.ULE(c,4096));word=p|(v<<16)|(c<<47)
rid,kind,off=z3.BitVecs('role kind offset',64);valid_event=z3.And(z3.UGE(rid,1),z3.ULE(rid,20),z3.Or(kind==1,kind==2),z3.ULE(off,4095));event=rid|(kind<<8)|(off<<16)
length,number,digit=z3.Ints('identifier_length decimal digit');new=number*10+digit;nd=z3.And(number>=0,number<=2147483647,digit>=0,digit<=9)
cases={
 'progress_roundtrip':(z3.And(valid,(word&65535)!=p),z3.unsat),
 'value_field_roundtrip':(z3.And(valid,(z3.LShR(word,16)&((1<<31)-1))!=v),z3.unsat),
 'physical_count_roundtrip':(z3.And(valid,(z3.LShR(word,47)&8191)!=c),z3.unsat),
 'physical_count_increment_no_carry':(z3.And(valid,z3.ULT(c,4096),z3.Or((z3.LShR(word+(1<<47),47)&8191)!=c+1,((word+(1<<47))&((1<<47)-1))!=(word&((1<<47)-1)))),z3.unsat),
 'event_wire_roundtrip':(z3.And(valid_event,z3.Or((event&255)!=rid,(z3.LShR(event,8)&255)!=kind,z3.LShR(event,16)!=off)),z3.unsat),
 'event_no_reserved_or_refusal_collision':(z3.And(valid_event,z3.Or(event==0,event==(1<<64)-1,z3.LShR(event,29)!=0)),z3.unsat),
 'identifier_length_increment_cap':(z3.And(length>=0,length<128,z3.Or(length+1>128,length+1<=0)),z3.unsat),
 'decimal_scaled_no_u64_wrap':(z3.And(nd,z3.Or(new*65536<0,new*65536>=1<<64)),z3.unsat),
 'mutation_count12bit_wrap':(z3.And(c==4096,(z3.LShR(word,47)&4095)!=c),z3.sat),
 'mutation_role_low4_truncation':(z3.And(valid_event,rid>15,(event&15)!=rid),z3.sat),
 'mutation_accept_decimal_over_cap':(z3.And(nd,new>2147483647,new*65536<1<<64),z3.sat)
};rows={}
for k,(expr,want) in cases.items():
 s=z3.Solver();s.add(expr);raw=s.to_smt2().encode();(H/(k+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;rows[k]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'finite native raw state/event packing and name/decimal bounded arithmetic only; no entire DFA machine proof or authenticated source history'},sort_keys=True,indent=2)+'\n')
print('8 UNSAT 3 SAT')
