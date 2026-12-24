"""Independent bounded full finite map event packing and canonical span arithmetic obligations."""
from pathlib import Path
import hashlib,json,sys,z3
H=Path(sys.argv[1]);H.mkdir();table=json.loads((Path(__file__).resolve().parent/'fullmap-table.json').read_bytes())
mask,off=z3.BitVecs('path_mask offset',64);valid=z3.And(z3.UGE(mask,1),z3.ULE(mask,(1<<43)-1),z3.ULE(off,1024));word=mask|(off<<43)
d=z3.Int('digits');pairs=[(n['canonical_start']-2+d if n['canonical_start_dynamic'] else n['canonical_start'],n['canonical_end']-2+d if n['canonical_end_dynamic'] else n['canonical_end']) for n in table['paths']];bd=z3.And(d>=1,d<=10)
cases={
 'path_mask_roundtrip':(z3.And(valid,(word&((1<<43)-1))!=mask),z3.unsat),
 'offset_roundtrip':(z3.And(valid,z3.LShR(word,43)!=off),z3.unsat),
 'word_reserved_bits_zero':(z3.And(valid,z3.LShR(word,54)!=0),z3.unsat),
 'distinct_no_event_refusal':(z3.And(valid,z3.Or(word==0,word==(1<<64)-1)),z3.unsat),
 'all43_canonical_spans_bounded':(z3.And(bd,z3.Or(*[z3.Or(a<0,a>=b,b>486+d) for a,b in pairs])),z3.unsat),
 'attribute_contained_in_instruction':(z3.And(bd,z3.Or(*[z3.Or(pairs[i][0]<pairs[j][0],pairs[i][1]>pairs[j][1]) for i,j in [(10,8),(33,29),(39,35)]])),z3.unsat),
 'callee_ref_contained_in_attribute':(z3.And(bd,z3.Or(*[z3.Or(pairs[i][0]<pairs[j][0],pairs[i][1]>pairs[j][1]) for i,j in [(34,33),(40,39)]])),z3.unsat),
 'mutation_42bit_mask':(z3.And(valid,(word&((1<<42)-1))!=mask),z3.sat),
 'mutation_offset_shift42':(z3.And(valid,z3.LShR(mask|(off<<42),43)!=off),z3.sat),
 'mutation_undynamic_final_term':(z3.And(bd,d!=2,pairs[42][0]!=table['paths'][42]['canonical_start']),z3.sat)
};rows={}
for name,(expr,want) in cases.items():
 solver=z3.Solver();solver.add(expr);raw=solver.to_smt2().encode();(H/(name+'.smt2')).write_bytes(raw);got=solver.check();assert got==want
 rows[name]={'result':str(got),'query_sha256':hashlib.sha256(raw).hexdigest(),'model':str(solver.model()) if got==z3.sat else None}
(H/'lemma.json').write_text(json.dumps({'solver':z3.get_version_string(),'queries':rows,'scope':'mask/offset wire packing, canonical span bounds and containment only; not full mapper machine proof or admission'},sort_keys=True,indent=2)+'\n')
print('full finite map independent lemma',len(rows),'7 UNSAT 3 SAT')
