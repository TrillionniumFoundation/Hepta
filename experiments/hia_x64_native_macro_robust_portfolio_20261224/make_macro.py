from pathlib import Path
import json,struct,hashlib,random,sys
d,S,R=map(Path,sys.argv[1:4])
p=json.loads((d/'ROBUST_PLAN.json').read_bytes());stack={r['name']:r for r in json.loads((S/'actual.json').read_bytes())['actual_graphs']};reg={r['name']:r for r in json.loads((R/'actual.json').read_bytes())['actual_cases']};rng=random.Random(202612241900);MASK=(1<<64)-1
def expect(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  u,w=v[x],v[y];v.append({1:u+w,2:u-w,3:u*w,4:u&w,5:u|w,6:u^w}[op]&MASK)
 return v[ret]
blob=bytearray(b'HIAMACR1'+struct.pack('<Q',len(p['groups'])))
for g in p['groups']:
 masks=[0,255,g['robust_revised_mask'],g['original_mask']];blob.extend(struct.pack('<6Q',g['group'],*masks,g['revised_experimental_budget_ns']))
 for name,inv in zip(g['cases'],g['invocations']):
  s,r=stack[name],reg[name];assert s['core_sha256']==r['core_sha256'];n=len(s['ops']);ret=s['result'];i=int(name.split('_')[1]);a=bytes.fromhex(s['variants']['pruned']['hex']);b=bytes.fromhex(r['machine_hex']);rows=[op|(x<<3)|(y<<9) for op,x,y in s['ops']]
  blob.extend(name.encode().ljust(16,b'\0'));blob.extend(struct.pack('<7Q',n,ret,inv,len(a),len(b),(i*2//96)*96,(i//96)*96));blob.extend(struct.pack('<'+'Q'*n,*rows));blob.extend(a);blob.extend(b)
  for x,y in [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(64)]:blob.extend(struct.pack('<3Q',x,y,expect(s['ops'],ret,x,y)))
(d/'macro.fixture').write_bytes(blob);(d/'MACRO_FIXTURE.json').write_text(json.dumps({'fixture_sha256':hashlib.sha256(blob).hexdigest(),'plan_sha256':hashlib.sha256((d/'ROBUST_PLAN.json').read_bytes()).hexdigest(),'new_runtime_input_seed':202612241900,'actual_groups':6,'cases_per_group':8,'label_order':['stack','register','robust_revised','original_mask_revised_budget']},sort_keys=True,indent=2)+'\n')
