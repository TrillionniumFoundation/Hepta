from pathlib import Path
import os,json,hashlib,stat,time,sys,traceback,lzma
base=Path("/home/qq/hia-audit-96e358051fdd-backend-native-derivation-S4-v1-artifacts")
base.mkdir(mode=0o700,exist_ok=False)
bundle=Path("/home/qq/hia-audit-96e358051fdd-backend-native-S3-v2-artifacts.json.xz")
compressed=bundle.read_bytes()
assert len(compressed)==14516 and hashlib.sha256(compressed).hexdigest()=="6c3cdb3fb247f030dd5ce3d08677c792a32d8554722e045be670f86d35eac818"
uncompressed=lzma.decompress(compressed,memlimit=67108864)
assert len(uncompressed)==95312 and hashlib.sha256(uncompressed).hexdigest()=="8b14880532976a25fa0dfe7bd52114524c13e4e3daabdea380b6d1a796be9982"
payload=json.loads(uncompressed)
assert type(payload) is dict and len(payload)==8 and all(Path(name).name==name and type(text) is str for name,text in payload.items())
for name,text in payload.items():
 raw=text.encode('utf-8');path=base/name
 with path.open('xb') as stream:stream.write(raw)
 assert path.read_bytes()==raw
script=base/'operator-native-derivation-S3-v4b.py'
assert len(script.read_bytes())==24110 and hashlib.sha256(script.read_bytes()).hexdigest()=='7cbeaf0cf2266fddadf2b7188ff596f73a698f1aac43601d9d23281e8a948e07'
source=Path("/home/qq/hia-audit-96e358051fdd-backend-source-S4-native-v2/source")
expected={'head':'17cd3de53a8da933cbe3425a3e5e11c2469c747e','tree':'af2d4aac2771c2867d3b4ab1657e191ef795f538','path':str(source)}
ready_raw=(source.parent/'RESULT.json').read_bytes()
assert len(ready_raw)==2382 and hashlib.sha256(ready_raw).hexdigest()=='21d102bf0d3d63e88391ab3b251be76ad09617709aa041a02412232488ece34a'
ready=json.loads(ready_raw)
assert ready['passed'] is True and ready['head']==expected['head'] and ready['tree']==expected['tree'] and ready['source_files']==9324 and ready['source_bytes']==600290683
assert ready['target']==str(source) and ready['parents']==['4ef0a2d360187b0ff05ed23257e071ff2ee25305']
assert ready['source_git_metadata_ready'] is True and ready['base_source_full_bytes_modes_head_index_tree_unchanged'] is True
assert ready['actual_target_manifest']=={'bytes':2755863,'sha256':'b65daf57d6e97a5fffcaf44aaadce2dbbd9a9a13ee9af52326b9dae5c9018e80'}
assert ready['actual_inherited_promisor_metadata']=={'extensions.partialclone':None,'remote.origin.partialclonefilter':'blob:none','remote.origin.promisor':'true'}
receipt=base/'operator-launch-receipt.json'
started=time.monotonic();record={'schema':'hepta.audit.native-source-launch-receipt-handshake.v1','source':expected,'key':"hia-96e358-backend-exact-S4-native-derivation-001",'handshake_preparation_limit_seconds':120,'original_native_aggregate_budget_seconds':1200,'h_supervisor_limit_seconds':1440,'native_workflow_started':False}
with (base/'LAUNCHER-START.json').open('x') as stream:json.dump(record,stream,sort_keys=True,indent=2);stream.write('\n')
try:
 while not receipt.exists():
  if time.monotonic()-started>=120:raise TimeoutError('real operator launch receipt was not published before preparation deadline')
  time.sleep(0.25)
 fd=os.open(receipt,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as stream:
  first=os.fstat(stream.fileno());assert stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_size<=65536
  raw=stream.read();last=os.fstat(stream.fileno())
 assert (first.st_ino,first.st_size,first.st_mtime_ns,first.st_ctime_ns)==(last.st_ino,last.st_size,last.st_mtime_ns,last.st_ctime_ns)
 data=json.loads(raw);assert data['schema']=='hepta.audit.operator-execution-binding.v1' and data['source']==expected
 launch=json.loads(data['launch_response']);job=launch['job']
 assert launch['audit_recorded'] is True and job['host']=='ai395' and job['launch_state']=='launched' and job['launch_error'] is None and job['execution_mode']=='operator'
 assert job['idempotency_key']==record['key'] and len(job['request_digest'])==64
 py='/home/qq/hia-audit-96e358051fdd-backend-native-venv312/bin/python'
 argv=[py,'-I','-B',str(script),'--source',str(source),'--expected-head',expected['head'],'--expected-tree',expected['tree'],'--source-files','9324','--source-bytes','600290683','--output',"/home/qq/hia-audit-96e358051fdd-backend-native-derivation-S4-v1",'--observer',"/home/qq/hia-audit-96e358051fdd-backend-native-derivation-S4-v1-observer",'--operator-launch-receipt',str(receipt),'--operator-key',record['key'],'--python',py]
 record.update(receipt={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},actual_operator_job_id=job['id'],actual_operator_request_digest=job['request_digest'],handshake_seconds=time.monotonic()-started,exec_argv=argv,prepared_for_native_workflow=True)
 with (base/'LAUNCHER-READY.json').open('x') as stream:json.dump(record,stream,sort_keys=True,indent=2);stream.write('\n')
 print(json.dumps({'state':'REAL_OPERATOR_RECEIPT_BOUND','job_id':job['id'],'source':expected,'handshake_seconds':record['handshake_seconds']}),flush=True)
 for ambient in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE'):
  os.environ.pop(ambient,None)
 os.execv(py,argv)
except BaseException:
 record['error']=traceback.format_exc();record['handshake_seconds']=time.monotonic()-started
 with (base/'LAUNCHER-FAILED.json').open('x') as stream:json.dump(record,stream,sort_keys=True,indent=2);stream.write('\n')
 print(json.dumps(record,sort_keys=True),flush=True);raise

