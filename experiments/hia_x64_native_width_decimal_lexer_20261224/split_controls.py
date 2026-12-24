"""Split actual raw numeric lexical receipts, reversible and exact."""
import json,hashlib,sys
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir();raw=src.read_bytes();z=json.loads(raw);files=[]
for key,block in [('ordinary_and_native_lexical_cases',32),('native_other_negative_controls',512),('existing_typed_planner_refusals',32)]:
 rr=z[key]
 for at in range(0,len(rr),block):
  a=rr[at:at+block];p=out/f'{key}-{at//block:02d}.json';p.write_bytes(wire(a));files.append({'path':p.name,'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'key':key,'offset':at,'rows':len(a)})
res={}
for f in files:res.setdefault(f['key'],[]).extend(json.loads((out/f['path']).read_bytes()))
assert wire(res)==raw
(out/'manifest.json').write_bytes(wire({'original_exact_sha256':sha(raw),'original_bytes':len(raw),'chunks':files,'reconstructed_byte_exact':True}))
