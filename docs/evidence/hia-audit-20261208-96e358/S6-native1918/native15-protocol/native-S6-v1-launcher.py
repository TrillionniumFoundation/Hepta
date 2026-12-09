from pathlib import Path
import os,json,hashlib,stat,time,sys,traceback,lzma
base=Path("/home/qq/hia-audit-96e358051fdd-backend-native-derivation-S6-v1-artifacts")
base.mkdir(mode=0o700,exist_ok=False)
bundle=Path("/home/qq/hia-audit-96e358051fdd-backend-native-S6-original-eight-v1.json.xz")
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
original_script=base/'operator-native-derivation-S3-v4b.py'
assert len(original_script.read_bytes())==24110 and hashlib.sha256(original_script.read_bytes()).hexdigest()=='7cbeaf0cf2266fddadf2b7188ff596f73a698f1aac43601d9d23281e8a948e07'
script=Path('/home/qq/hia-audit-96e358051fdd-backend-native-S6-v1-observer.py')
assert len(script.read_bytes())==24632 and hashlib.sha256(script.read_bytes()).hexdigest()=='85cf650565d89b62bedc31ad0d4022ca5af7ba42d69b543e35e8a4c767ba9da8'
source=Path("/home/qq/hia-audit-96e358051fdd-backend-source-S6-native-v1/source")
expected={'head':'4eb0ef02608b1c0bb5fb8069da6ed39d317eb8d2','tree':'4713bf94d2d44a323e34d446aff605441c85f210','path':str(source)}
ready_raw=(source.parent/'RESULT.json').read_bytes()
assert len(ready_raw)==23379 and hashlib.sha256(ready_raw).hexdigest()=='803d87d003bae4da964962ec86255edb5582bdf1d3249358f6cd0d074487e6ec'
ready=json.loads(ready_raw)
assert ready['schema']=='hepta.audit.actual-S6-private-AI-materialization.v1'
assert ready['passed'] is True and ready['head']==expected['head'] and ready['tree']==expected['tree'] and ready['source_files']==9375 and ready['source_bytes']==604665602
assert ready['source']==str(source) and ready['parents']==['18fe607db5f0c0b0b1ff950c7115e5d15e282095']
assert ready['source_git_metadata_ready'] is True and ready['all_parent_source_objects_full_bytes_verified'] is True and ready['all_current_source_bytes_modes_blobs_verified'] is True
assert ready['full_source_and_Git_metadata_terminal_unchanged'] is True and ready['fixed_inputs_terminal_unchanged'] is True and ready['errors']==[]
assert ready['source_manifest']=={'bytes':2770626,'sha256':'bb762aecb636e08bbe5f7b0c205023ba1171bfca581848d87e74422a24f2a719','mode':384,'path':str(source.parent/'INPUTS.json')}
assert ready['source_object_database_has_alternates'] is False and ready['missing_parent_objects']==[]
assert ready['old_index_read'] is False and ready['old_worktree_read'] is False and ready['old_source_written'] is False and ready['network_fetch_allowed'] is False
assert ready['native_execution'] is False and ready['original15_qualified'] is False and ready['fresh_cold_qualified'] is False
receipt=base/'operator-launch-receipt.json'
started=time.monotonic();record={'schema':'hepta.audit.native-source-launch-receipt-handshake.v1','source':expected,'key':"hia-96e358-backend-exact-S6-native-derivation-001",'handshake_preparation_limit_seconds':120,'original_native_aggregate_budget_seconds':1200,'h_supervisor_limit_seconds':1440,'native_workflow_started':False}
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
 argv=[py,'-I','-B',str(script),'--source',str(source),'--expected-head',expected['head'],'--expected-tree',expected['tree'],'--source-files','9375','--source-bytes','604665602','--output',"/home/qq/hia-audit-96e358051fdd-backend-native-derivation-S6-v1",'--observer',"/home/qq/hia-audit-96e358051fdd-backend-native-derivation-S6-v1-observer",'--operator-launch-receipt',str(receipt),'--operator-key',record['key'],'--python',py]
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

