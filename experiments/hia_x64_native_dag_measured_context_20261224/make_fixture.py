from pathlib import Path
import json,sys,random,struct,hashlib
D,BASE=map(Path,sys.argv[1:3]);seed=int(sys.argv[3]);phase=sys.argv[4];r=json.loads((BASE/'actual.json').read_bytes());selection=random.Random(202612241815);rng=random.Random(seed)
chosen=[]
for n in range(1,5):chosen+=selection.sample([x for x in r['actual_rows'] if x['historical'] and len(x['ops'])==n],12)
mask=(1<<64)-1
def expect(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  a,b=v[x],v[y];v.append({1:a+b,2:a-b,3:a*b,4:a&b,5:a|b,6:a^b}[op]&mask)
 return v[ret]
rows=[];selected=[]
for r in chosen:
 name=r['name'];n=int(name.split('_')[-1]);codes=[bytes.fromhex(x) for x in r['candidate_actual_bytes']];assert all(len(c)<=32 for c in codes)
 vals=[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(64)]
 fixtures=b''.join(struct.pack('<QQQ',a,b,expect(r['ops'],r['result'],a,b)) for a,b in vals)
 rows.append(name.encode().ljust(16,b'\0')+struct.pack('<6Q',n//96,len(codes[0]),len(codes[1]),len(codes[2]),len(codes[3]),64)+b''.join(codes)+fixtures);selected.append({'name':name,'descriptor':r['desc'],'costs':r['candidate_costs'],'ops':len(r['ops'])})
out=D/(phase+'.bin');out.write_bytes(b'HIAMCTX1'+struct.pack('<Q',len(rows))+b''.join(rows));(D/(phase+'-fixture.json')).write_text(json.dumps({'seed':seed,'rows':len(rows),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'selection':selected},sort_keys=True,indent=2)+'\n')
