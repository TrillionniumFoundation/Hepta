from pathlib import Path
import json,random,struct,hashlib,sys
d=Path(sys.argv[1]);proto=json.loads((d/'HELDOUT_PROTOCOL.json').read_text());rng=random.Random(proto['seed'])
rows=[];class_counts=[0,0,0]
for i in range(proto['cases']):
 k=i%3;class_counts[k]+=1
 if k==0:
  p=[rng.getrandbits(64) for _ in range(3)];cap=rng.getrandbits(32);w=rng.getrandbits(32)
 elif k==1:
  p=[rng.getrandbits(64) for _ in range(3)];cap=(1<<32)-1;w=rng.getrandbits(32)
 else:
  p=[(rng.randrange(100000,250001)<<32)|rng.randrange(100000,300001) for _ in range(3)]
  cap=rng.choice([163840,307200,rng.randrange(100000,300001)]);w=rng.choice([1,16|(1<<16),1<<16,0])
 costs=[((q>>32)*(w&65535)+(q&0xffffffff)*((w>>16)&65535),j) for j,q in enumerate(p) if (q&0xffffffff)<=cap]
 want=min(costs)[1] if costs else 3
 rows.append((cap,w,*p,want))
blob=b''.join(struct.pack('<6Q',*row) for row in rows);(d/'HELDOUT_INPUTS.bin').write_bytes(blob)
(d/'HELDOUT_MANIFEST.json').write_text(json.dumps({'cases':len(rows),'class_counts':class_counts,'input_sha256':hashlib.sha256(blob).hexdigest(),'protocol_sha256':hashlib.sha256((d/'HELDOUT_PROTOCOL.json').read_bytes()).hexdigest()},sort_keys=True,indent=2)+'\n')
print(len(rows),class_counts)
