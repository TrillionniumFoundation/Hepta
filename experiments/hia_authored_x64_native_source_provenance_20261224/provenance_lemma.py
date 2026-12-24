"""Independent native event word and canonical span arithmetic obligations, not full machine proof."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir()
id,kind,off=z3.BitVecs('id kind offset',64);B=z3.BitVecVal
valid=z3.And(z3.UGE(id,1),z3.ULE(id,5),z3.UGE(kind,1),z3.ULE(kind,3),z3.ULE(off,1023))
code=id|(kind<<8);hasstart=z3.Or(kind==1,kind==3);hasend=z3.Or(kind==2,kind==3);start=z3.If(hasstart,off,B(0,64));end=z3.If(hasend,z3.If(code==515,off,off+1),B(0,64));word=code|(start<<10)|(end<<21)
d=z3.Int('digits');spans=[(141,142,False,False),(147,148,False,False),(354,355,True,True),(360,361,True,True),(366,367,True,True),(177,189,False,True),(397,418,True,True),(448,469,True,True),(186,188,False,True),(410,416,True,True),(461,467,True,True)]
pairs=[(a-2+d if x else a,b-2+d if y else b) for a,b,x,y in spans]
cases={
 'event_id_roundtrip':(z3.And(valid,(word&255)!=id),z3.unsat),
 'event_kind_roundtrip':(z3.And(valid,(z3.LShR(word,8)&3)!=kind),z3.unsat),
 'event_start_roundtrip':(z3.And(valid,(z3.LShR(word,10)&2047)!=start),z3.unsat),
 'event_end_roundtrip':(z3.And(valid,(z3.LShR(word,21)&2047)!=end),z3.unsat),
 'nonzero_and_nonrefusal':(z3.And(valid,z3.Or(word==0,word==B((1<<64)-1,64),z3.LShR(word,32)!=0)),z3.unsat),
 'canonical_all_spans_bounded':(z3.And(d>=1,d<=10,z3.Or(*[z3.Or(a<0,a>=b,b>486+d) for a,b in pairs])),z3.unsat),
 'canonical_one_byte_params':(z3.And(d>=1,d<=10,z3.Or(*[b-a!=1 for a,b in pairs[:5]])),z3.unsat),
 'canonical_lexical_subspans':(z3.And(d>=1,d<=10,z3.Or(pairs[8][1]-pairs[8][0]!=d,pairs[9][1]-pairs[9][0]!=6,pairs[10][1]-pairs[10][0]!=6,*[z3.Or(pairs[i][0]<pairs[j][0],pairs[i][1]>pairs[j][1]) for i,j in [(8,5),(9,6),(10,7)]])),z3.unsat),
 'mutation_event_end_wrong_shift':(z3.And(valid,hasend,(z3.LShR(code|(start<<10)|(end<<20),21)&2047)!=end),z3.sat),
 'mutation_decimal_end_includes_separator':(z3.And(valid,code==515,end!=off+1),z3.sat),
 'mutation_undynamic_outer':(z3.And(d>=1,d<=10,d!=2,pairs[2][0]!=354),z3.sat)
};rows={}
for name,(expr,want) in cases.items():
 solver=z3.Solver();solver.add(expr);raw=solver.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);got=solver.check();assert got==want
 rows[name]={'result':str(got),'query_sha256':hashlib.sha256(raw).hexdigest(),'model':str(solver.model()) if got==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'event wire packing and bounded canonical span arithmetic only; not full machine or source admission proof'},sort_keys=True,indent=2)+'\n')
print('native provenance independent lemma',len(rows),'8 UNSAT 3 SAT')
