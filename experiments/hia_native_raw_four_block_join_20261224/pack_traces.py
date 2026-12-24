"""Lossless compact trace custody: exact pair record dictionary and framed byte chunks.
Each dictionary row is a complete actual pair-result receipt (raw names, observed step digest, terminal state).
The ordinal index preserves all invocation occurrences. No equality or planner uses a hash.
"""
from pathlib import Path
import hashlib,json,gzip,sys
src=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=False,separators=(',',':')).encode()
raw=gzip.decompress(src.read_bytes());data=json.loads(raw);unique=[];ids=[];seen={}
for x in data['pairs']:
 k=wire(x)
 if k not in seen:seen[k]=len(unique);unique.append(x)
 ids.append(seen[k])
compact={**data,'pairs':{'dictionary':unique,'invocation_ordinals':ids}}
payload=wire(compact);chunks=[]
for i in range(0,len(payload),700000):
 b=payload[i:i+700000];g=gzip.compress(b,mtime=0,compresslevel=9);name=f'frame-{len(chunks):03d}.gz';(dest/name).write_bytes(g);chunks.append({'path':name,'raw_bytes':len(b),'raw_sha256':sha(b),'gzip_bytes':len(g),'gzip_sha256':sha(g)})
r=json.loads(b''.join(gzip.decompress((dest/x['path']).read_bytes()) for x in chunks));r['pairs']=[r['pairs']['dictionary'][i] for i in r['pairs']['invocation_ordinals']];assert wire(r)==raw
(dest/'manifest.json').write_text(json.dumps({'original_raw_bytes':len(raw),'original_raw_sha256':sha(raw),'original_gzip_sha256':sha(src.read_bytes()),'compact_raw_sha256':sha(payload),'pair_invocations':len(ids),'unique_complete_pair_receipts':len(unique),'chunks':chunks,'exact_reconstruction':True},sort_keys=True,indent=2)+'\n')
print('chunks',len(chunks),'total compressed',sum(x['gzip_bytes'] for x in chunks),'max frame',max(x['gzip_bytes'] for x in chunks),'exact',sha(raw))
