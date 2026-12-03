"""Capture four preselected original native VM requests; execute no native code."""
from pathlib import Path
from hashlib import sha256
import argparse,importlib.util,json,struct,time,types,zipfile
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--artifact',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--reader',type=Path,default=ROOT/'tools/hia_reference_word_journal_reader.py')
parser.add_argument('--frozen-manifest',type=Path,default=ROOT/'docs/evidence/hia_reference_word_access/real-packet-capture.json')
args=parser.parse_args()
OUT=args.output.resolve()
OUT.mkdir(mode=0o700,parents=True,exist_ok=False)
READER=args.reader.resolve(strict=True)
frozen_raw=args.frozen_manifest.read_bytes()
assert sha256(frozen_raw).hexdigest()=='bbb2f0cfbbdf50404c7860f603c0278581e2db997fcf16227a8db52a90a98c34'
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
selected=json.loads("{\"reference-bulk\":{\"eligible_vm_runs\":58,\"phase\":\"fresh/cold.native-cold/cold/qualification/reference-bulk/evidence.hiaqj\",\"row\":{\"args\":[4,216,20,0,0],\"child_reaped\":1,\"cleanup_ns\":null,\"elapsed_ns\":1614904,\"exit_code\":0,\"failure\":0,\"id\":212,\"image_handle\":4,\"image_origin\":{\"bytes\":708381,\"node\":3,\"op\":1,\"sha256\":\"1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69\"},\"index\":5440,\"mode\":0,\"op\":5,\"output_complete\":1,\"output_durable\":1,\"owner_receipt_bytes\":128,\"payload_bytes\":21,\"payload_sha256\":\"ac1406f978372288f12c45c07f2c23f47d799f2db495f59c1083a916d29a3605\",\"receipt_sha256\":\"bff2f812864fc4cbf06eb71a5af42fc12a0b65ab6ba8fcca688b95bce57a7976\",\"request_bytes\":215,\"result_bytes\":551,\"result_sha256\":\"b46a1fa0e35dfab9f724ed56bc632c1e9aa12312b3e73a759b06dc4309d66ac4\",\"returncode\":0,\"shared_bytes\":0,\"source_handle\":216,\"source_origin\":{\"bytes\":8176,\"node\":5435,\"op\":14,\"sha256\":\"d2ca74999c4c46bef4e08f6016df4ee73d2dac12e2ea3148b593406a33d4bdd5\"},\"status\":0,\"status_kind\":\"HIASBR01.stop_reason\",\"stderr_bytes\":0,\"stdout_bytes\":144,\"stop_reason\":0,\"wait_status\":0},\"selection\":\"largest complete original input bytes, earliest record index on ties; chosen before candidate timings\"},\"reference-core\":{\"eligible_vm_runs\":5,\"phase\":\"fresh/cold.native-cold/cold/qualification/reference-core/evidence.hiaqj\",\"row\":{\"args\":[22,26,20,0,0],\"child_reaped\":1,\"cleanup_ns\":null,\"elapsed_ns\":4098708,\"exit_code\":0,\"failure\":0,\"id\":21,\"image_handle\":22,\"image_origin\":{\"bytes\":708381,\"node\":39,\"op\":1,\"sha256\":\"1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69\"},\"index\":308,\"mode\":0,\"op\":5,\"output_complete\":1,\"output_durable\":1,\"owner_receipt_bytes\":128,\"payload_bytes\":21,\"payload_sha256\":\"ac1406f978372288f12c45c07f2c23f47d799f2db495f59c1083a916d29a3605\",\"receipt_sha256\":\"1fb06049a41567a67ba9c4e4d0948d02843e5f05482dbf076a26cf30cd69cdfe\",\"request_bytes\":215,\"result_bytes\":559,\"result_sha256\":\"21f6554f63e0effd338fca98c2ce4080408d878abf22ea960de13dc02374b7f5\",\"returncode\":0,\"shared_bytes\":0,\"source_handle\":26,\"source_origin\":{\"bytes\":36456,\"node\":303,\"op\":14,\"sha256\":\"80cf0fd68a8a0fdd6f1201da28deb14ac0addaf9c9f8b7188b3915532fb8bfc7\"},\"status\":0,\"status_kind\":\"HIASBR01.stop_reason\",\"stderr_bytes\":0,\"stdout_bytes\":152,\"stop_reason\":0,\"wait_status\":0},\"selection\":\"largest complete original input bytes, earliest record index on ties; chosen before candidate timings\"},\"reference-owned\":{\"eligible_vm_runs\":39,\"phase\":\"fresh/cold.native-cold/cold/qualification/reference-owned/evidence.hiaqj\",\"row\":{\"args\":[22,48,20,0,0],\"child_reaped\":1,\"cleanup_ns\":null,\"elapsed_ns\":1063198,\"exit_code\":0,\"failure\":0,\"id\":25,\"image_handle\":22,\"image_origin\":{\"bytes\":708381,\"node\":39,\"op\":1,\"sha256\":\"1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69\"},\"index\":2033,\"mode\":0,\"op\":5,\"output_complete\":1,\"output_durable\":1,\"owner_receipt_bytes\":128,\"payload_bytes\":21,\"payload_sha256\":\"ac1406f978372288f12c45c07f2c23f47d799f2db495f59c1083a916d29a3605\",\"receipt_sha256\":\"e753cc37c0f69623c699510701e4c0d7817a43f0a7e6359602df5dbf9f93ee5a\",\"request_bytes\":215,\"result_bytes\":567,\"result_sha256\":\"08d4b9ddeb09bdd280f9417e659a75269f0d1cc8e6997c4405f25d443f799e8d\",\"returncode\":0,\"shared_bytes\":0,\"source_handle\":48,\"source_origin\":{\"bytes\":2104,\"node\":2028,\"op\":14,\"sha256\":\"b61d2a295b306749b23a96ad9369081e31a4a6346ac0e4ee2ae36107fbcc2027\"},\"status\":0,\"status_kind\":\"HIASBR01.stop_reason\",\"stderr_bytes\":0,\"stdout_bytes\":160,\"stop_reason\":0,\"wait_status\":0},\"selection\":\"largest complete original input bytes, earliest record index on ties; chosen before candidate timings\"}}")
base={'index':3137,'source_node':3131,'input_bytes':157389,'input_sha256':'e42c5c4e8d65cc0b5803af5c6ea9f8183976b52b194145bf3d484b674d4a6dc5','stdout_sha256':'ec2d31a9ac940c88f8dc1c4ddd4617d8e1d55e3690eec9f6039c8692469285ce'}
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

started=time.monotonic()
ZIP=args.artifact.resolve(strict=True);before=ZIP.stat()
assert before.st_size==422139310
h=sha256()
with ZIP.open('rb') as f:
 while part:=f.read(1<<20):h.update(part)
assert h.hexdigest()=='8f17072daaa3da99ba8ee1ae15dd045b5a1cbf4f3709cc36ad07070b1cf1d25d'
report={'schema':'hepta.hia.reference-word-packet-capture.v1','qualification':False,'native_calls_executed':0,'artifact':{'bytes':before.st_size,'sha256':h.hexdigest()},'reader':pin(READER.read_bytes()),'reader_controls':controls,'cases':{},'complete_phases':{}}
with zipfile.ZipFile(ZIP) as z:
 names=z.namelist();assert len(names)==len(set(names))
 final_name=next(n for n in names if n.endswith('/cold/final-cold.json'))
 final_raw=z.read(final_name);final=json.loads(final_raw);assert final['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS' and len(final['phases'])==60
 phases={p['id']:p for p in final['phases']}
 report['final_cold']=dict(member=final_name,**pin(final_raw))
 for phase in ('base','reference-core','reference-owned','reference-bulk'):
  if phase=='base':targets={3131,3137}
  else:row=selected[phase]['row'];targets={row['index'],row['source_origin']['node']}
  collected.clear()
  member='fresh/cold.native-cold/cold/qualification/'+phase+'/evidence.hiaqj'
  raw=z.read(member);assert sha256(raw).hexdigest()==phases[phase]['journal_sha256']
  result=analyze(raw)
  assert result['diagnostic_complete'] and result['complete_records']==phases[phase]['node_count']
  if phase=='base':
   eligible=[r for r in result['runs'] if (r.get('image_origin') or {}).get('sha256')=='86bb8987049bc6a5b6b18deddbcaecfd41f56198fd5bda1559e7ccc1610f5d42']
   assert len(eligible)==1 and eligible[0]['index']==3137
   row=eligible[0];assert row['source_origin']['node']==3131
   assert pin(collected[3131]['result'])=={'bytes':base['input_bytes'],'sha256':base['input_sha256']}
   selection='only complete VM30m request in base phase; retained hot-profile request 3137'
   profile='export-30m'
  else:
   eligible=[r for r in result['runs'] if (r.get('image_origin') or {}).get('sha256')=='1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69']
   assert len(eligible)==selected[phase]['eligible_vm_runs']
   row=max(eligible,key=lambda r:(r['source_origin']['bytes'],-r['index']))
   assert row==selected[phase]['row']
   selection=selected[phase]['selection'];profile='owned'
  item=collected[row['index']];wire=item['result'];assert pin(wire)=={'bytes':row['result_bytes'],'sha256':row['result_sha256']}
  obs=reader.receipt_observation(wire[:1048640],len(wire));assert obs['returncode']==0 and obs['stderr_bytes']==0 and obs['child_reaped']==1 and obs['output_complete']==1 and obs['output_durable']==1
  words=struct.unpack_from('<8Q',wire);begin=64+words[3];wanted=wire[begin:begin+words[1]]
  assert len(wanted)==row['stdout_bytes']
  if phase=='base':assert sha256(wanted).hexdigest()==base['stdout_sha256']
  source=collected[row['source_origin']['node']]['result'];assert pin(source)=={k:row['source_origin'][k] for k in ('bytes','sha256')}
  prefix=item['prefix'];payload=prefix[item['header'][4]*8:]
  assert pin(payload)=={'bytes':row['payload_bytes'],'sha256':row['payload_sha256']}
  assert payload==struct.pack('<QQ',1,5)+b'child'
  case={'profile':profile,'phase':phase,'member':member,'selection':selection,'eligible_original_vm_runs':len(eligible),'original_run':row,'input':save(phase+'.input',source),'stdout':save(phase+'.expected-stdout',wanted),'full_receipt':save(phase+'.receipt',wire),'raw_record_prefix':save(phase+'.prefix',prefix),'argv':['child'],'native_argv_payload_hex':payload.hex()}
  report['cases'][phase]=case
  report['complete_phases'][phase]={k:result[k] for k in ('physical_bytes','physical_sha256','complete_records','complete_run_records','logical_bytes','diagnostic_complete')}
  print(json.dumps({'phase':phase,'input':case['input'],'stdout':case['stdout'],'native_calls_executed':0}),flush=True)
after=ZIP.stat();assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
report['capture_elapsed_seconds']=time.monotonic()-started
save('ACTUAL-CAPTURE.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
frozen=json.loads(frozen_raw)
left=dict(report);right=dict(frozen)
left.pop('capture_elapsed_seconds');right.pop('capture_elapsed_seconds')
assert left==right,'complete independently regenerated capture differs'
saved=save('CAPTURE.json',frozen_raw)
print(json.dumps({'complete':True,'report':saved,'cases':len(report['cases']),'elapsed_seconds':report['capture_elapsed_seconds']}),flush=True)
