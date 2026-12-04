"""Seal complete diagnostic request and original-data comparison into Git carriers."""
from pathlib import Path
import base64,gzip,hashlib,io,json,tarfile,time

BASE=Path('/tmp/hia-cold-tail-diagnostic-a0c846c577cc-v1')
OUT=BASE/'custody'

def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def write(name,raw):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(raw)
 assert p.read_bytes()==raw
 return pin(raw)

def save(name,value):return write(name,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def main():
 start=time.monotonic_ns();OUT.mkdir(exist_ok=False)
 history={'schema':'hepta.D29.diagnostic-history-and-scope.v1',
  'diagnostic_head':'52116449269c3d86307ba71d661dce05d5cc5f14','diagnostic_tree':'d583d3c28e8a1bc0ce5115f4e9ec757cf459f0dc',
  'diagnostic_parent_current_D29':'e8a5be5ee8da35f89abd7205ca7da2af1e03c105','native_executed':False,'product_ref_created':False,
  'old_D26_diagnostic_unreferenced_unexecuted':'9cb8e4bdc65bd8283e57e4e29eda2b564f6d8651',
  'D29_diagnostic_object_transport_reset':'An execution-runtime reset interrupted the first create-tree call. A subsequent fresh GET of the exact expected tree returned 404. The same content tree was then created, the current diagnostic commit was created separately, and its complete actual parent/tree API was read back. No ref or native task was started by these operations.',
  'comparison_reader_history':[
   {'reader':'read_original_comparison_v1.py','outcome':'reported data-reader KeyError: hosted Python master author was incorrectly looked up in the 1897 native authority map','product_failure':False},
   {'reader':'read_original_comparison.py','outcome':'reported data-reader assertion: original strace -qq suppresses normal +++ exited lines; complete parent SIGCHLD records must be used instead','product_failure':False},
   {'reader':'read_original_comparison_v3.py','outcome':'completed data-only full comparison; 26 original driver and 24 archive natural exits bound through complete SIGCHLD/PID chains; 2 driver and 1 archive explicit kills retained','product_failure_reclassified':False}],
  'partial_local_master_author_copy':{'file':'master-author-heads.json','retained_pin':pin((BASE/'master-author-heads.json').read_bytes()),
   'valid_complete_JSON':False,'replacement_complete_copy':'master-author-heads.full.json','original_partial_retained':True},
  'original_evidence_cross_references':{
   'A1_complete_28_profiles_plans_full_exec_trace':'c3ab2a4384df454f9fe39ef715a719eb99aa8e36',
   'A1_complete_small_original_owner_request':'99f56a713937c18dac13b9bad7386dcdcaed7fbc',
   'D27_complete_2115_original_raw_members':'a65eddadeb5ec6234e011143ac22db5f22b2b7af',
   'F26_actual_successful_five_v2_cold_report':'bfb1f96e53f60da2fb85994fced299c54f9c27cb',
   'F29_verified_original_complete_small_evidence':'e17c5fd3118288180adb06e38ba9d0f5e18d9e34',
   'D29_actual_13_delivery_complete_original_custody':'8781e6d3ba93936d9cf20c45ceebead28efeda93'},
  'scope':['All current diagnostic code, exact source inventories, minimal Git objects, process requests and supporting source/data comparison files are preserved below.',
   'The packet contains full original F29 Formal exec trace as gzip and the clearly marked synthetic timestamp-decorated trace as gzip. The latter is data-only parser coverage, not an observed native timing trace.',
   'Original A1 raw encoded journals/archives and complete F29 Formal ZIP are not duplicated here. Existing complete profiles/raw evidence and complete inventory/CRC bindings remain explicit cross-references.',
   'A1 cleanup failure and F29 verified 180-second timeout remain original FAIL; different successful runs are never substituted.',
   'ROG CPython 3.14.4 and pinned existing tools differ from GitHub CPython 3.12.14. This proposed run is current-source ROG observation, not GitHub qualification or paired performance proof.',
   'No earlier rejected specialized Worker43 or dynamic-write-alias/address experiment is included or retried.']}
 raw=(json.dumps(history,sort_keys=True,indent=2)+'\n').encode()
 with (BASE/'HISTORY.json').open('xb') as f:f.write(raw)
 originals={
  'comparison-inputs/F26-success-original-cold-report.json':Path('/workspace/scratch/a0c846c577cc/f26-original-five-v2-complete/identity/cold-report.json'),
  'comparison-inputs/F29-formal-original-cold-report.json':Path('/tmp/f29-original-positive-workflows-v1/formal/selected/hia-formal-cold.json'),
  'comparison-inputs/F29-formal-complete-original-inventory.json':Path('/tmp/f29-original-positive-workflows-v1/formal/full-readback.json'),
  'comparison-inputs/A1-original-prepare-pair.py':Path('/workspace/scratch/a0c846c577cc/f27-paired-cold-request-v1/prepare_pair.py'),
  'comparison-inputs/A1-original-cold-owner.bin':Path('/workspace/scratch/a0c846c577cc/f27-paired-cold-request-v1/execution/A1-cold-owner.original.bin'),
  'comparison-inputs/F29-verified-original-cold-owner.receipt':Path('/tmp/hia-F29-verified-original-a0c846c577cc-v1/selected/verified-native-cold.native-cold/cold/process-owner.receipt')}
 for name,p in originals.items():
  dst=BASE/name;dst.parent.mkdir(parents=True,exist_ok=True)
  with dst.open('xb') as f:f.write(p.read_bytes())
 files=[]
 for p in sorted(BASE.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(BASE)
  if rel.parts[0]=='custody' or '__pycache__' in rel.parts:continue
  assert 'private' not in p.name and 'download' not in p.name
  files.append((rel.as_posix(),p))
 rows=[];buffer=io.BytesIO()
 with tarfile.open(fileobj=buffer,mode='w',format=tarfile.PAX_FORMAT) as archive:
  for name,p in files:
   raw=p.read_bytes();rows.append({'path':name,**pin(raw)})
   item=tarfile.TarInfo(name);item.size=len(raw);item.mode=0o600;item.uid=item.gid=item.mtime=0
   archive.addfile(item,io.BytesIO(raw))
 rawtar=buffer.getvalue();packet=gzip.compress(rawtar,mtime=0)
 packetpin=write('complete-request-comparison-and-controls.tar.gz',packet)
 with tarfile.open(fileobj=io.BytesIO(gzip.decompress(packet)),mode='r:') as archive:
  seen=[]
  for item in archive:
   assert item.isfile();body=archive.extractfile(item).read();seen.append({'path':item.name,**pin(body)})
 assert seen==rows
 carriers=[]
 for i,at in enumerate(range(0,len(packet),524288)):
  chunk=packet[at:at+524288];carrier=base64.b64encode(chunk)+b'\n';name=f'carriers/{i:04d}.base64'
  carriers.append({'path':name,'offset':at,'decoded':pin(chunk),'carrier':write(name,carrier)})
 index={'schema':'hepta.D29.cold-sync-diagnostic-request-complete-custody.v1','native_executed':False,
  'diagnostic_source_head':'52116449269c3d86307ba71d661dce05d5cc5f14','evidence_parent':'e17c5fd3118288180adb06e38ba9d0f5e18d9e34',
  'packet':packetpin,'complete_files':rows,'full_file_count':len(rows),'full_decoded_bytes':sum(r['bytes'] for r in rows),
  'carriers':carriers,'first_complete_packet_read_verified':True,'second_fresh_Git_read_verified':False,
  'elapsed_ns':time.monotonic_ns()-start}
 save('INDEX.json',index)
 textfiles=['diagnostic-D29/run_diagnostic.py','diagnostic-D29/prepare_request.py','diagnostic-D29/read_trace_admission.py',
  'diagnostic-D29/inputs/spec.json','diagnostic-D29/process-start-prepare.json','diagnostic-D29/process-start-execute.json',
  'diagnostic-D29/before.py','diagnostic-D29/after.py','diagnostic-D29/change.patch','diagnostic-D29/inverse.json',
  'diagnostic-D29/source-review.json','diagnostic-D29/request-review.json','diagnostic-D29/original-owner-controls.json',
  'diagnostic-D29/trace-admission/report.json','diagnostic-D29/trace-admission/original-native-call.py',
  'diagnostic-D29/commit-api.json','HISTORY.json','read_original_comparison_v3.py','prepare_custody.py']
 upload=[]
 for name in textfiles:
  p=BASE/name;raw=p.read_bytes();raw.decode('utf-8');upload.append({'local':str(p),'path':'D29-sync-diagnostic-request-v1/'+name,**pin(raw)})
 for p in [OUT/'INDEX.json',*(OUT/r['path'] for r in carriers)]:
  raw=p.read_bytes();raw.decode('utf-8');upload.append({'local':str(p),'path':'D29-sync-diagnostic-request-v1/custody/'+p.relative_to(OUT).as_posix(),**pin(raw)})
 save('UPLOAD.json',upload)
 print(json.dumps({'files':len(rows),'decoded_bytes':index['full_decoded_bytes'],'packet':packetpin,'carriers':len(carriers),'uploads':len(upload),'elapsed_ns':index['elapsed_ns']},sort_keys=True))

if __name__=='__main__':main()
