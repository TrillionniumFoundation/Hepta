"""Capture four preselected complete original frontend requests, with zero native calls."""
from pathlib import Path
from hashlib import sha256
import argparse,importlib.util,json,struct,time,types,zipfile
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--artifact',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--frozen-capture',type=Path,required=True)
parser.add_argument('--reader',type=Path,required=True)
args=parser.parse_args()
frozen_raw=args.frozen_capture.read_bytes()
assert sha256(frozen_raw).hexdigest()=='6e0d1590beb2b94453b7054dda357a815f794da0e1bac85c66db2e1d1c06a11e'
frozen=json.loads(frozen_raw)
OUT=args.output.resolve();OUT.mkdir(mode=0o700,exist_ok=False)
READER=args.reader.resolve()
assert sha256(READER.read_bytes()).hexdigest()=='2c1352da0155689e598f73d7f95003aad5675747619aa1652100a5a2f837a462'
spec=importlib.util.spec_from_file_location('original_reader',READER)
reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
controls=reader.control_tests()
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def save(name,raw,mode=0o400):
 p=OUT/name
 with p.open('xb') as f:f.write(raw)
 p.chmod(mode);assert p.read_bytes()==raw
 return dict(path=name,**pin(raw))
selected={name:{'phase':row['phase'],'journal':row['member'],'row':row['original_run'],
 'eligible_count':row['eligible_original_runs'],'selection':row['selection']} for name,row in frozen['cases'].items()}
targets=set();collected={}
class Capture:
 def __init__(self):
  self.header=bytearray();self.active=None;self.records={};self.complete=0
 def feed(self,data):
  at=0
  while at<len(data):
   if self.active is None:
    take=min(64-len(self.header),len(data)-at)
    self.header.extend(data[at:at+take]);at+=take
    if len(self.header)<64:continue
    h=struct.unpack('<8Q',self.header);self.header.clear()
    assert h[0]==int.from_bytes(b'HIAQJL01','little') and h[1]==self.complete
    assert h[4]<=128 and h[5]<=1048576
    selected=h[1] in targets
    assert not selected or h[6]<=2<<20
    self.active={'h':h,'prefix_left':h[4]*8+h[5],'result_left':h[6],
                 'prefix':bytearray(),'result':bytearray(),'selected':selected}
   a=self.active
   for left,out in (('prefix_left','prefix'),('result_left','result')):
    if a[left]:
     take=min(a[left],len(data)-at)
     if a['selected']:a[out].extend(data[at:at+take])
     at+=take;a[left]-=take
     if a[left]:break
   if not a['prefix_left'] and not a['result_left']:
    if a['selected']:
     assert a['h'][1] not in self.records
     self.records[a['h'][1]]={k:bytes(a[k]) for k in ('prefix','result')}
     self.records[a['h'][1]]['header']=a['h']
    self.complete+=1;self.active=None
class CapturedRecords(reader.Records):
 def __init__(self):
  super().__init__();self.capture=Capture()
 def feed(self,data):
  super().feed(data);self.capture.feed(data)
 def report(self):
  out=super().report()
  assert self.capture.complete==self.complete
  assert not self.capture.active and not self.capture.header
  assert set(self.capture.records)==targets
  collected.update(self.capture.records)
  return out
collected={}
analyze=types.FunctionType(reader.analyze.__code__,
 dict(reader.analyze.__globals__,Records=CapturedRecords),
 reader.analyze.__name__,reader.analyze.__defaults__,reader.analyze.__closure__)

ZIP=args.artifact.resolve()
meta=ZIP.stat();h=sha256()
with ZIP.open('rb') as f:
 while block:=f.read(1<<20):h.update(block)
assert meta.st_size==373692481 and h.hexdigest()=='400eb55b31f3e547c7c8600c57a468aa6bcdd858e39d433cf59680f7f88b61bb'
report={'schema':'hepta.hia.frontend-inline-real-packet-capture.v1','qualification':False,
 'native_calls_executed':0,'parent_cold_pass':False,'artifact':{'bytes':meta.st_size,'sha256':h.hexdigest()},
 'reader':pin(READER.read_bytes()),'reader_controls':controls,'selection':frozen['selection'],
 'cases':{},'complete_phases':{},'images':{}}
started=time.monotonic()
with zipfile.ZipFile(ZIP) as z:
 catalog=json.loads(z.read('cold-chain/cold/source/docs/HIA_COLD_PLAN_CATALOG.json'))
 expected={r['id']:r for r in catalog};assert len(expected)==60
 for phase in sorted({v['phase'] for v in selected.values()}):
  group={k:v for k,v in selected.items() if v['phase']==phase}
  targets={n for v in group.values() for n in (v['row']['index'],v['row']['source_origin']['node'])}
  collected.clear()
  member=next(iter(group.values()))['journal'];raw=z.read(member);result=analyze(raw)
  assert result['diagnostic_complete'] and result['complete_records']==expected[phase]['node_count']
  for key,spec in group.items():
   original=spec['row'];digest=original['image_origin']['sha256']
   eligible=[r for r in result['runs'] if (r.get('image_origin') or {}).get('sha256')==digest
    and r['returncode']==0 and r['output_complete']==1 and r['output_durable']==1 and r['child_reaped']==1]
   assert len(eligible)==spec['eligible_count']
   row=max(eligible,key=lambda r:(r['source_origin']['bytes'],-r['index']));assert row==original
   item=collected[row['index']];wire=item['result'];assert pin(wire)=={'bytes':row['result_bytes'],'sha256':row['result_sha256']}
   obs=reader.receipt_observation(wire[:1048640],len(wire))
   assert obs['returncode']==0 and obs['stderr_bytes']==0 and obs['child_reaped']==1 and obs['output_complete']==1 and obs['output_durable']==1
   words=struct.unpack_from('<8Q',wire);begin=64+words[3];wanted=wire[begin:begin+words[1]]
   assert len(wanted)==row['stdout_bytes']
   source=collected[row['source_origin']['node']]['result'];assert pin(source)=={k:row['source_origin'][k] for k in ('bytes','sha256')}
   prefix=item['prefix'];payload=prefix[item['header'][4]*8:]
   assert pin(payload)=={'bytes':row['payload_bytes'],'sha256':row['payload_sha256']}
   argc,=struct.unpack_from('<Q',payload);at=8;argv=[];assert 1<=argc<=8
   for _ in range(argc):
    size,=struct.unpack_from('<Q',payload,at);at+=8;assert 1<=size<=4096
    value=payload[at:at+size];assert len(value)==size and b'\0' not in value;at+=size;argv.append(value.decode('ascii'))
   assert at==len(payload) and argv[0]=='child'
   role=key.split('-',1)[0]
   assert argv==(['child','--agent-compact'] if role=='assembly' else ['child'])
   case={'role':role,'phase':phase,'member':member,'selection':spec['selection'],'eligible_original_runs':len(eligible),
    'original_run':row,'input':save(key+'.input',source),'stdout':save(key+'.expected-stdout',wanted),
    'full_receipt':save(key+'.receipt',wire),'raw_record_prefix':save(key+'.prefix',prefix),'argv':argv,
    'native_argv_payload_hex':payload.hex()}
   report['cases'][key]=case
   print(json.dumps({'case':key,'input':case['input'],'stdout':case['stdout'],'argv':argv}),flush=True)
  report['complete_phases'][phase]={k:result[k] for k in ('physical_bytes','physical_sha256','complete_records','complete_run_records','logical_bytes','diagnostic_complete')}
 for role,index in (('assembly',53),('projector',54)):
  member='build/toolchain/roots/artifact-%03d-qualification_%s'%(index,role);raw=z.read(member)
  wanted=next(v['row']['image_origin'] for k,v in selected.items() if k.startswith(role+'-'))
  assert pin(raw)=={k:wanted[k] for k in ('bytes','sha256')}
  report['images'][role]=dict(member=member,**save('original-'+role+'.elf',raw,mode=0o500))
after=ZIP.stat();assert (meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
elapsed=time.monotonic()-started
assert report=={k:v for k,v in frozen.items() if k!='capture_elapsed_seconds'}, 'complete independent capture differs from the fixed observation'
# CAPTURE.json is copied historical input metadata, never a newly minted execution
# receipt. The independent recovery has its own report and performs zero native calls.
save('CAPTURE.json',frozen_raw)
recovery={'schema':'hepta.hia.frontend-inline-packet-recovery.v1','passed':True,
 'native_calls_executed':0,'frozen_capture':pin(frozen_raw),'all_four_inputs_and_outputs_exact':True,
 'all_three_original_phase_journals_complete':True,'recovery_elapsed_seconds':elapsed,
 'whole_cold_qualified':False,'adoption_granted':False}
print(json.dumps({'complete':True,'cases':len(report['cases']),'recovery':save('RECOVERY.json',(json.dumps(recovery,sort_keys=True,indent=2)+'\n').encode())}),flush=True)
