from pathlib import Path
import gzip, hashlib, io, json, tarfile, zipfile
ROOT=Path(__file__).resolve().parent
raw=(ROOT/'original.zip').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='1e40282fc9e5524026f50db7c93f318fe410abb373f23a39731fa251b46f0967'
with zipfile.ZipFile(io.BytesIO(raw)) as z: inner=z.read('hia-direct-aarch64-native.tar.gz')
with tarfile.open(fileobj=io.BytesIO(gzip.decompress(inner)),mode='r:') as t: data={r.name:t.extractfile(r).read() for r in t if r.isfile()}
prefix='hia-direct-aarch64-native/'
b=data[prefix+'REPORT.json'];assert b==(ROOT/'ORIGINAL_REPORT.json').read_bytes();r=json.loads(b)
assert r['host_before']==r['host_after']
assert r['host_before']['machine']=='aarch64' and r['host_before']['python_elf_machine']==183
assert r['source_inventory_equal'] and (r['source_files'],r['source_bytes'])==(4865,67488124)
assert r['budgets_seconds']=={'execute':25,'link':45,'object':30,'runtime_compile':35}
assert len(r['commands'])==140 and [x['number']for x in r['commands']]==list(range(140))
for x in r['commands']:
 base=prefix+'commands/'+format(x['number'],'04d')+'-'+x['label']+'/'
 assert json.loads(data[base+'RESULT.json'])==x
 assert x['complete'] and x['terminal_echild'] and x['capture_error'] is None
 for stream in ('stdout','stderr'):
  v=data[base+stream];assert len(v)==x[stream+'_bytes'] and hashlib.sha256(v).hexdigest()==x[stream+'_sha256']
assert len(r['results'])==34 and len({x['name']for x in r['results']})==34
positive_calls=positive_scenarios=negative_scenarios=0
for x in r['results']:
 name=x['name'];assert x['prepared'] and x['native_observed'] and x['returncode']==x['expected_returncode']
 commands=[c for c in r['commands']if c['label']=='execute-'+name]
 assert len(commands)==1 and commands[0]['returncode']==x['expected_returncode']
 assert json.loads(data[prefix+name+'/RESULT.json'])==x
 elf=data[prefix+name+'/program.elf'];obj=data[prefix+name+'/core.o']
 assert hashlib.sha256(elf).hexdigest()==x['final_elf']['sha256'] and len(elf)==x['final_elf']['bytes']
 assert hashlib.sha256(obj).hexdigest()==x['object']['object_sha256'] and len(obj)==x['object']['object_bytes']
 assert x['elf_inventory']['machine']==183 and x['elf_inventory']['no_unresolved_symbols']
 assert x['object']['external_object_compiler_or_assembler'] is False and x['object']['llvm_imported'] is False
 if x['expected_returncode']==0:
  assert x['observed_cases']==[[i,int(y['expected'])&((1<<64)-1)]for i,y in enumerate(x['rows'])]
  assert x['observed_counters']==[x['expected_counters']]
  positive_calls+=len(x['rows']);positive_scenarios+=1
 else: negative_scenarios+=1
assert positive_calls==r['expected_positive_call_denominator']==354 and (positive_scenarios,negative_scenarios)==(7,27)
for x in r['results']:
 c=next(c for c in r['commands']if c['label']=='execute-'+x['name'])
 base=prefix+'commands/'+format(c['number'],'04d')+'-'+c['label']+'/'
 cases=[];counters=[]
 assert data[base+'stderr']==b''
 for line in data[base+'stdout'].decode('ascii').splitlines():
  f=line.split()
  if f[:2]==['HIA_DIRECT_AARCH64','case']:
   assert len(f)==4;cases.append([int(f[2]),int(f[3])])
  elif f[:2]==['HIA_AARCH64','resources']:
   assert len(f)==6;counters.append([int(v)for v in f[2:]])
  else: raise ValueError('unrecognized original target output')
 assert cases==x['observed_cases'] and counters==x['observed_counters']
out={'status':'PASS','schema':'hepta.audit.aarch64-original-record-consistency.v1','source':'57f637c243b66b8e6a1b647a4bfb79cc6124adcc','run':49476282240,'artifact':16851878836,'report_sha256':hashlib.sha256(b).hexdigest(),'scenarios':34,'positive_scenarios':7,'expected_rejections':27,'positive_calls':354,'commands':140,'raw_streams':280,'full_u64_results_equal_expected':True,'original_stdout_independently_parsed':True,'original_elapsed_ns':r['elapsed_ns'],'source_inventory_files':4865,'source_inventory_bytes':67488124,'data_only':True,'native_executed_by_reader':False,'whole_product_qualified':False}
text=json.dumps(out,sort_keys=True,indent=2)+'\n'
print(text)
(ROOT/'RECORD_CONSISTENCY.json').write_text(text)
