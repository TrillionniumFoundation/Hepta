"""Project one completed private chain using the checked-in field inventory."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy,subprocess
if not __debug__:
 raise RuntimeError('Assertions required. Run without -O.')
src,folder=map(lambda s:Path(s).resolve(),sys.argv[1:3])
head=subprocess.check_output(['git','-C',src,'rev-parse','HEAD']).decode().strip()
def pin(raw):return sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())
template=read(src/'docs/evidence/hia-native-550254a/m3.json')
raw=(folder/'chain.json').read_bytes()
r=json.loads(raw)
assert r['head']==head and r['status']=='LOCAL_M3_DEVELOPMENT_CHAIN_PASS'
out={k:r[k] for k in template if k not in ('private_chain_sha256','steps')}
out['private_chain_sha256']=pin(raw)
out['steps']=[]
for expected,row in zip(template['steps'],r['steps'],strict=True):
 assert expected['step']==row['step']
 receipt=(folder/row['receipt']).resolve()
 assert receipt.is_relative_to(folder)
 raw_child=receipt.read_bytes()
 assert pin(raw_child)==row['sha256']
 x=json.loads(raw_child)
 assert x['status']==row['status']
 extra={}
 if row['step']=='generations':
  gen=(folder/'generations/report.json').read_bytes()
  assert pin(gen)==x['report_sha256']
  extra=json.loads(gen);extra['stage_count']=len(extra['stages'])
 if row['step'].endswith('-controls'):
  extra={k:len(x[k]) for k in ('native_cases','package_positives','package_rejections')}
 if row['step'].endswith('-worker'):
  assert all(v is True for v in x['checks'].values())
  extra={k:len(x[k]) for k in ('checks','tool_calls','worker_calls')}
  extra['compiler']={k:x['complete_compiler'][k] for k in expected['compiler']}
 complete={**x,**extra,**row}
 out['steps'].append({k:complete[k] for k in expected})
data=(json.dumps(out,indent=2,sort_keys=True)+'\n').encode()
assert b'/home/' not in data and b'/tmp/' not in data and b'/workspace/' not in data
target=Path(sys.argv[3]).resolve()
if target.exists(): assert target.read_bytes()==data
else:target.write_bytes(data)
runpy.run_path(str(src/'docs/evidence/hia-native-f94386a/check.py'))['check_chain'](target,head)
print(head, out['status'], len(out['steps']))
print('SHA256',pin(data))
