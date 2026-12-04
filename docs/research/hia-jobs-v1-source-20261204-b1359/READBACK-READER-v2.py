from pathlib import Path
import hashlib,json,os,re,stat,time,zipfile
root=Path('/home/qian-qi/hia-jobs-v1-original-artifact-47418869247-20261204-b1359-v1')
target=root/'ORIGINAL.zip'
started=time.monotonic_ns()
expected_version='2050:51556770:755615:1796416676774001119:1796416676774001119'
def version():
 s=target.stat()
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600
 return ':'.join(str(x) for x in (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns))
assert version()==expected_version
total=0;digest=hashlib.sha256()
with target.open('rb') as stream:
 while chunk:=stream.read(65536):total+=len(chunk);digest.update(chunk)
assert total==755615 and digest.hexdigest()=='ed9e05b2269a6d99b2e09ad7c2dbb3053ae27d6575381baaad7c466276d92941'
data={}
members=[]
with zipfile.ZipFile(target) as archive:
 for entry in archive.infolist():
  assert not entry.is_dir()
  assert entry.file_size<=8388608
  assert not entry.filename.startswith('/') and '..' not in Path(entry.filename).parts
  raw=archive.read(entry)
  assert len(raw)==entry.file_size
  assert entry.filename not in data
  data[entry.filename]=raw
  members.append({'name':entry.filename,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'crc32':entry.CRC})
required={'RESULT.json','SOURCE-DELTA.json','ORIGINAL-SOURCE.json','ORIGINAL-CONTROL-PLAN.json',
          'authored/mcp_jobs_v1_bridge_process.hepta'}
assert required<=set(data),sorted(data)
result=json.loads(data['RESULT.json'])
assert result['source_commit']=='ddec41e7276791839523d0d8d59b3afe477fcd37'
assert result['source_tree']=='6f4b3754202f3929787988fdb7c19d734b535858'
assert result['source_parent']=='b11771029bb1356fc5363fd9836dba5e4ad7b3d8'
assert result['passed'] is True and result['original_control_count']==35
assert result['whole_cold_qualified'] is False and result['whole_native_delivery_qualified'] is False
assert result['installation_or_mcp_qualified'] is False
source=data['authored/mcp_jobs_v1_bridge_process.hepta']
assert len(source)==249916 and hashlib.sha256(source).hexdigest()=='326811706c4fe5cdcc79913103c8c276dc60de8109a55973baec12013692c4f7'
assert hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest()=='1c3bf332b043b74ed598abfda3b28b5b7be1621b'
plan=json.loads(data['ORIGINAL-CONTROL-PLAN.json'])
assert plan['expected_tests']==35 and len(plan['tests'])==35 and len(set(plan['tests']))==35
original=json.loads(data['ORIGINAL-SOURCE.json'])
assert len(original['files'])==8720 and original['head']==result['source_commit'] and original['tree']==result['source_tree']
owners={}
for label,result_key in [('normal-author','author'),('original-release-controls','original_controls')]:
 request_raw=data[label+'/OWNER.json.request.json'];request=json.loads(request_raw)
 receipt_raw=data[label+'/OWNER.json'];receipt=json.loads(receipt_raw)
 wrapper=json.loads(data[label+'/RESULT.json'])
 assert hashlib.sha256(request_raw).hexdigest()==receipt['request_sha256']
 assert hashlib.sha256(receipt_raw).hexdigest()==wrapper['owner']['receipt_sha256']
 assert receipt['implementation_sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
 assert request['qualification_seconds']==receipt['qualification_seconds']==120
 assert request['cleanup_seconds']==receipt['cleanup_seconds']==3
 assert receipt['status']=='OWNED_PROCESS_COMPLETED' and receipt['returncode']==0
 assert receipt['exit_observed_before_deadline'] and not receipt['timed_out'] and not receipt['interrupted_signals']
 cleanup=receipt['cleanup']
 assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild']
 assert not cleanup['errors'] and not cleanup['remaining_direct_children'] and not cleanup['deadline_exceeded']
 assert wrapper['owner']==result[result_key]
 for stream in ['stdout','stderr']:
  raw=data[label+'/'+stream]
  assert len(raw)==wrapper[stream]['bytes'] and hashlib.sha256(raw).hexdigest()==wrapper[stream]['sha256']
 assert not data[label+'/OWNER.json.stderr.log']
 owners[label]={'request_sha256':hashlib.sha256(request_raw).hexdigest(),'receipt_sha256':hashlib.sha256(receipt_raw).hexdigest(),'qualification_work_ns':cleanup['started_ns']-request['started_ns'],'cleanup_ns':cleanup['elapsed_ns'],'exit_code':receipt['returncode'],'echild':cleanup['observed_echild'],'leader_reaped':cleanup['leader_reaped']}
stderr=data['original-release-controls/stderr'].decode()
actual=re.findall(r'^(.+?) \(([^)]+)\) \.\.\. ok$',stderr,re.M)
assert len(actual)==35 and all(cls.endswith('.'+name) for name,cls in actual)
assert set(cls for name,cls in actual)==set(plan['tests'])
assert 'Ran 35 tests in 79.445s' in stderr and stderr.rstrip().endswith('OK')
report={'schema':'hepta.hia.jobs-v1-original-artifact-independent-readback.v1','artifact_id':15884198756,'run_id':47418869247,'job_id':145341785870,'zip_bytes':total,'zip_sha256':digest.hexdigest(),'member_count':len(members),'expanded_bytes':sum(x['bytes'] for x in members),'members':members,'all_crc_and_complete_member_sha256_read':True,'original_tracked_source_files':len(original['files']),'generated_source':{'bytes':len(source),'sha256':hashlib.sha256(source).hexdigest(),'git_blob':'1c3bf332b043b74ed598abfda3b28b5b7be1621b'},'owners':owners,'original_declared_and_executed_controls':35,'native_or_installed_mcp_qualification_claimed':False,'elapsed_ns':time.monotonic_ns()-started}
raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
assert version()==expected_version
report['archive_version_unchanged']=True
report['previous_reader_failure']={'job_id':'1a242c7098d-e37d-b3df','exit_code':1,'site':'line 70: duplicate method suffix in unittest id reader','product_or_control_reexecuted':False}
p=root/'READBACK-v2.json'
with p.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
print(json.dumps({'status':'PASS','path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'members':len(members),'owners':owners,'elapsed_ns':report['elapsed_ns']},sort_keys=True))
