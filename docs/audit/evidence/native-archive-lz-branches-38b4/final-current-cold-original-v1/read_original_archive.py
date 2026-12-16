"""Read the complete fixed failed cold archive as data; execute no product."""
from pathlib import Path, PurePosixPath
import hashlib, json, os, stat, struct, time, zipfile

ROOT=Path(__file__).resolve().parent
ZIP=ROOT/'original.zip'
OUT=ROOT/'readback'
EXPECTED={"bytes":159398095,"git_blob":"d626be58d0321ef833367c68b7f44cff614a1e49","sha256":"00ff6c4a4e97d94713dd232a60540583112457cf8e44ddc3fa39988a987264cf"}
NAMES=('magic status owner_pid request_parent_pid started_ns deadline_ns timeout_seconds '
 'cleanup_budget_ns leader_pid leader_returncode deadline_expired leader_terminal_observed '
 'final_empty_scan kernel_echild source_state_error signal_number event_count event_overflow '
 'identity_count cleanup_started_ns cleanup_deadline_ns cleanup_expired leader_reaped '
 'report_time_ns final_owned_count max_owned_scan max_identities_and_events '
 'max_proc_stat_bytes format_version reserved29 reserved30 reserved31').split()

def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())

def stamp(s):
 return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink]

def encoded(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()

OUT.mkdir(exist_ok=False);started=time.monotonic();before=stamp(ZIP.stat())
sha=hashlib.sha256();git=hashlib.sha1(b'blob '+str(ZIP.stat().st_size).encode()+b'\0');size=0
with ZIP.open('rb') as stream:
 for b in iter(lambda:stream.read(1048576),b''):size+=len(b);sha.update(b);git.update(b)
assert dict(bytes=size,sha256=sha.hexdigest(),git_blob=git.hexdigest())==EXPECTED
rows=[];selected={}
with zipfile.ZipFile(ZIP) as z:
 infos=z.infolist();assert len(infos)==2028 and sum(i.file_size for i in infos)==718561340
 assert len({i.filename for i in infos})==len(infos)
 for i in infos:
  name=i.filename;path=PurePosixPath(name);mode=i.external_attr>>16
  assert str(path)==name and not path.is_absolute() and '..' not in path.parts and '\\' not in name and '\0' not in name
  assert not i.is_dir() and stat.S_ISREG(mode) and not i.flag_bits&1
  sh=hashlib.sha256();gh=hashlib.sha1(b'blob '+str(i.file_size).encode()+b'\0');n=0
  with z.open(i) as f:
   for b in iter(lambda:f.read(1048576),b''):n+=len(b);sh.update(b);gh.update(b)
  assert n==i.file_size
  row=dict(path=name,bytes=n,sha256=sh.hexdigest(),git_blob=gh.hexdigest(),crc32=i.CRC,compressed_bytes=i.compress_size,archive_mode=mode,mode=stat.S_IMODE(mode));rows.append(row)
  keep=name.startswith('observation/') or name.startswith('chain/') and (name.count('/')<=1 or name.endswith(('qualification.json','FIRST_FAILURE.json','process-owner.receipt')))
  if keep:
   p=OUT/'members'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(i));selected[name]={k:row[k] for k in ('bytes','sha256','git_blob')}
 owner_raw=z.read('chain/cold/process-owner.receipt');assert owner_raw[:8]==b'HIACOR01'
 words=struct.unpack_from('<32Q',owner_raw);assert len(owner_raw)==256+words[16]*40+words[18]*48
 header=dict(zip(NAMES,words));header['magic']='HIACOR01'
 decoded={'header':header,'native_until_cleanup_ns':words[19]-words[4],'cleanup_ns':words[23]-words[19],'original_pin':pin(owner_raw),'reader_executes_native':False}
 (OUT/'OWNER_DECODE.json').write_bytes(encoded(decoded))
 outer=json.loads(z.read('observation/RESULT.json'));chain=json.loads(z.read('chain/qualification.json'))
 assert outer['status']=='FAIL' and outer['source_head']=='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0'
 assert outer['source_tree']=='d505ded60ec6f80c10c2bd14a02e9a897db3c640'
 assert outer['source_modified'] is False and outer['whole_cold_qualified'] is False
 assert stamp(ZIP.stat())==before
 manifest=dict(schema='hepta.audit.original-cold-archive-members.v1',run_id=49752910836,job_id=153268453219,artifact_id=16978330555,archive=EXPECTED,member_count=len(rows),expanded_bytes=sum(r['bytes'] for r in rows),members=rows)
 (OUT/'MANIFEST.json').write_bytes(encoded(manifest))
 result=dict(schema='hepta.audit.failed-cold-original-data-readback.v1',status='DATA_INTEGRITY_PASS_ORIGINAL_COLD_FAIL',
  run_id=49752910836,job_id=153268453219,artifact_id=16978330555,archive=EXPECTED,
  member_count=len(rows),expanded_bytes=manifest['expanded_bytes'],every_member_crc_sha_git_checked=True,
  original_outer_status=outer['status'],original_outer_seconds=outer['wall_seconds'],
  original_source_head=outer['source_head'],original_source_tree=outer['source_tree'],
  source_modified=outer['source_modified'],source_unchanged=outer['source_unchanged'],
  actual_owner=decoded,selected=selected,fresh_archive_physical_stamp=before,
  original_failure_preserved=True,source_or_native_executed=False,whole_cold_qualified=False,
  whole_native_delivery_qualified=False,readback_seconds=time.monotonic()-started)
 (OUT/'RESULT.json').write_bytes(encoded(result))
 print(json.dumps({'readback':result,'original_chain':chain},sort_keys=True,indent=2))
