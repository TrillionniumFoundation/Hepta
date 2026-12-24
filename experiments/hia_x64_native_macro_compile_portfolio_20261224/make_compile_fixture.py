import json,struct,hashlib,sys
from pathlib import Path
d,S,R=map(Path,sys.argv[1:4]);stack=json.loads((S/'actual.json').read_bytes());reg=json.loads((R/'actual.json').read_bytes())
sm={x['name']:x for x in stack['actual_graphs']};rm={x['name']:x for x in reg['actual_cases']};names=json.loads((R/'bench-fixture.json').read_bytes())['selection'];assert len(names)==48
raw=[]
for name in names:
 s,r=sm[name],rm[name];assert s['core_sha256']==r['core_sha256'] and s['ops']==r['ops'] and s['result']==r['result']
 n=len(s['ops']);ret=s['result'];rows=[op|(a<<3)|(b<<9) for op,a,b in s['ops']];a=bytes.fromhex(s['variants']['pruned']['hex']);b=bytes.fromhex(r['machine_hex']);raw.append(name.encode().ljust(16,b'\0')+struct.pack('<4Q',n,ret,len(a),len(b))+struct.pack('<'+'Q'*n,*rows)+a+b)
blob=b'HIACPLT1'+struct.pack('<Q',len(raw))+b''.join(raw);(d/'compile.fixture').write_bytes(blob)
(d/'FIXTURE.json').write_text(json.dumps({'names':names,'compile_fixture_sha256':hashlib.sha256(blob).hexdigest(),'stack_report_sha256':hashlib.sha256((S/'actual.json').read_bytes()).hexdigest(),'register_report_sha256':hashlib.sha256((R/'actual.json').read_bytes()).hexdigest(),'stack_so_sha256':hashlib.sha256((S/'planner.so').read_bytes()).hexdigest(),'register_so_sha256':hashlib.sha256((R/'planner.so').read_bytes()).hexdigest()},indent=2,sort_keys=True)+'\n')
