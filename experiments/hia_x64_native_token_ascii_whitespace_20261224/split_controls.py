"""Split actual raw native byte-control receipts into compact files; exact reversible JSON custody."""
import json,hashlib,sys
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
source=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir();raw=source.read_bytes();z=json.loads(raw);files=[];base={k:v for k,v in z.items() if k!='fixed_and_state_negative'};p=out/'other-controls.json';p.write_bytes(wire(base));files.append({'path':p.name,'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'kind':'other'})
rr=z['fixed_and_state_negative']
for i in range(0,len(rr),512):
 a=rr[i:i+512];p=out/f'negative-{i//512:02d}.json';p.write_bytes(wire(a));files.append({'path':p.name,'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'kind':'negative','rows':len(a),'offset':i})
replay=json.loads((out/files[0]['path']).read_bytes());replay['fixed_and_state_negative']=[]
for f in files[1:]:replay['fixed_and_state_negative'].extend(json.loads((out/f['path']).read_bytes()))
assert wire(replay)==raw
(out/'manifest.json').write_bytes(wire({'original_exact_sha256':sha(raw),'original_bytes':len(raw),'chunks':files,'reconstructed_byte_exact':True}))
