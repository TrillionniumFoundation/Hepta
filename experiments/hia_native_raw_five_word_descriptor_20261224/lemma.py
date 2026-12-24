"""Independent bounded native factor-event/body word arithmetic, no whole-machine proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir()
off,v=z3.BitVecs('offset value',64);ev=2|(off<<2)|(v<<16);valid=z3.And(z3.ULE(off,4095),z3.ULE(v,(1<<31)-1))
a,b,c,d,e=z3.BitVecs('arg0 arg1 arg2 arg3 ret_slot',64)
def rng(x,n):return z3.And(z3.UGE(x,1),z3.ULE(x,n))
args=z3.And(rng(a,3),rng(b,3),rng(c,4),rng(d,4),rng(e,5))
def rec(op,dest,x,y):return z3.BitVecVal(op,64)|(z3.BitVecVal(dest,64)<<4)|(x<<8)|(y<<12)
r0=rec(1,2,z3.BitVecVal(15,64),z3.BitVecVal(15,64));r1=rec(2,3,a-1,b-1);r2=rec(3,4,c-1,d-1);r3=rec(4,15,e-1,z3.BitVecVal(15,64));helper=r0|(r1<<16)|(r2<<32)|(r3<<48)
q0=rec(5,3,a-1,b-1);q1=rec(5,4,c-1,d-1);q2=rec(4,15,e-1,z3.BitVecVal(15,64));outer=q0|(q1<<16)|(q2<<32)
def field(word,i,bit):return z3.LShR(word,i*16+bit)&15
cases={
 'factor_event_kind_and_span_roundtrip':(z3.And(valid,z3.Or((ev&3)!=2,(z3.LShR(ev,2)&8191)!=off)),z3.unsat),
 'factor_value_roundtrip':(z3.And(valid,(z3.LShR(ev,16)&((1<<31)-1))!=v),z3.unsat),
 'factor_event_reserved_bits_clean':(z3.And(valid,z3.Or(z3.LShR(ev,47)!=0,(ev&(1<<15))!=0,ev==(1<<64)-1)),z3.unsat),
 'helper_fixed_opcode_and_dest':(z3.And(args,z3.Or(*[z3.Or(field(helper,i,0)!=op,field(helper,i,4)!=dst) for i,(op,dst) in enumerate([(1,2),(2,3),(3,4),(4,15)])])),z3.unsat),
 'helper_actual_bound_args':(z3.And(args,z3.Or(field(helper,1,8)!=a-1,field(helper,1,12)!=b-1,field(helper,2,8)!=c-1,field(helper,2,12)!=d-1,field(helper,3,8)!=e-1)),z3.unsat),
 'outer_fixed_opcode_and_dest':(z3.And(args,z3.Or(*[z3.Or(field(outer,i,0)!=op,field(outer,i,4)!=dst) for i,(op,dst) in enumerate([(5,3),(5,4),(4,15)])])),z3.unsat),
 'outer_actual_bound_args_and_high_zero':(z3.And(args,z3.Or(field(outer,0,8)!=a-1,field(outer,0,12)!=b-1,field(outer,1,8)!=c-1,field(outer,1,12)!=d-1,field(outer,2,8)!=e-1,z3.LShR(outer,48)!=0)),z3.unsat),
 'actual_body_word_nonrefusal':(z3.And(args,z3.Or(helper==0,outer==0,helper==(1<<64)-1,outer==(1<<64)-1)),z3.unsat),
 'mutation_wrong_factor_shift':(z3.And(valid,v!=0,(z3.LShR(2|(off<<2)|(v<<15),16)&((1<<31)-1))!=v),z3.sat),
 'mutation_swapped_argument_changes_body':(z3.And(args,a!=b,rec(5,3,a-1,b-1)!=rec(5,3,b-1,a-1)),z3.sat),
 'mutation_missing_record_shift':(z3.And(args,helper!=(r0|(r1<<16)|(r2<<16)|(r3<<48))),z3.sat)
};rows={}
for k,(expr,want) in cases.items():
 s=z3.Solver();s.add(expr);raw=s.to_smt2().encode();(H/(k+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;rows[k]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'counterexample':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'finite factor-event and positional body bitfield arithmetic; no complete machine proof or admission'},sort_keys=True,indent=2)+'\n')
print('8 UNSAT 3 SAT')
