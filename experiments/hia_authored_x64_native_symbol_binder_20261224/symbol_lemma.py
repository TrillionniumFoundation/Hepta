"""Independent finite packed identifier/scope/typed word arithmetic, not whole native verifier proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();x,y,c,d=z3.Ints('prefix1 prefix2 char1 char2');ln=z3.Int('len');payload=z3.Int('payload');width=z3.Int('width');scope=z3.Int('count');names=z3.Ints('s0 s1 s2 s3 s4');q=z3.Int('candidate')
bounds=z3.And(x>=0,y>=0,c>=0,c<128,d>=0,d<128)
# Finite 0..6 prior length, exact 49-bit payload maximum.
append=z3.Or(*[z3.And(ln==i,payload>=0,payload<128**i,c>=0,c<128) for i in range(7)])
active=[scope>i for i in range(5)]
valid=z3.And(scope>=0,scope<=5,q>0,*[z3.If(active[i],names[i]>0,names[i]==0) for i in range(5)],*[z3.Or(z3.Not(active[i]),z3.Not(active[j]),names[i]!=names[j]) for i in range(5) for j in range(i+1,5)])
hits=[z3.If(q==n,1,0) for n in names];resolved=z3.IntVal(0)
for i,n in enumerate(names):resolved=z3.If(q==n,i+1,resolved)
new=z3.If(z3.And(resolved==0,scope<5),scope+1,0)
rs=[z3.BitVec(f'r{i}',64) for i in range(4)];rm=z3.And(*[z3.ULE(v,65535) for v in rs]);word=rs[0]|(rs[1]<<16)|(rs[2]<<32)|(rs[3]<<48)
cases={
 'base128_append_injective':(z3.And(bounds,x*128+c==y*128+d,z3.Or(x!=y,c!=d)),z3.unsat),
 'bounded_payload_no_wrap':(z3.And(append,z3.Or(payload*128+c<0,payload*128+c>=1<<49)),z3.unsat),
 'scope_unique_match':(z3.And(valid,z3.Sum(hits)>1),z3.unsat),
 'resolve_only_visible_ordinal':(z3.And(valid,resolved!=0,z3.Or(resolved<1,resolved>scope)),z3.unsat),
 'resolve_exact_absence':(z3.And(valid,(resolved==0)!=(z3.Sum(hits)==0)),z3.unsat),
 'define_only_fresh_available_slot':(z3.And(valid,new!=z3.If(z3.And(z3.Sum(hits)==0,scope<5),scope+1,0)),z3.unsat),
 'four_record_word_roundtrip':(z3.And(rm,z3.Or(*[(z3.LShR(word,i*16)&65535)!=rs[i] for i in range(4)])),z3.unsat),
 'mutation_base64_alias':(z3.And(bounds,x*64+c==y*64+d,z3.Or(x!=y,c!=d)),z3.sat),
 'mutation_inactive_zero_lookup':(z3.And(scope==1,names[0]>0,names[1]==0,names[2]==0,names[3]==0,names[4]==0,q==0,resolved>scope),z3.sat),
 'mutation_duplicate_visible':(z3.And(scope==2,names[0]==q,names[1]==q,q>0,names[2]==0,names[3]==0,names[4]==0,z3.Sum(hits)>1),z3.sat)
};rows={}
for k,(e,want) in cases.items():
 s=z3.Solver();s.add(e);raw=s.to_smt2().encode();(H/(k+'.smt2')).write_bytes(raw);actual=s.check();assert actual==want;rows[k]={'result':str(actual),'query_sha256':hashlib.sha256(raw).hexdigest(),'model':str(s.model()) if actual==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'finite packing/scope arithmetic, not whole emitted native binder safety proof'},sort_keys=True,indent=2)+'\n')
print('7 UNSAT 3 SAT')
