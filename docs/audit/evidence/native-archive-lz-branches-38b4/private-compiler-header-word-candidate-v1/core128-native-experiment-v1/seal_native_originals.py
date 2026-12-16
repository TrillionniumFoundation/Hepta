"""Seal the sole128 component observation as data; do not execute any product."""
from pathlib import Path
import hashlib,json,stat,zipfile
P=Path(__file__).resolve().parent;H=P/'native-audit-v1';A=H/'attempt001';D=P/'native-custody';D.mkdir(mode=0o700)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def physical(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
r=json.loads((A/'RESULT.json').read_bytes());reader=json.loads((P/'native-readback-v1/READBACK.json').read_bytes())
assert r['success'] is True and r['completed_native_component_calls']==5 and reader['status']=='COMPLETE_ORIGINAL_DATA_READBACK_PASS'
assert r['target_executed'] is False and r['installed_entry_executed'] is False
members={}
def add(name,p):
 assert name not in members
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not p.is_symlink()
 b=p.read_bytes();assert physical(p)==[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
 members[name]=(b,s.st_mode)
for p in sorted(H.iterdir()):
 if p.is_file():add('observer/'+p.name,p)
for p in sorted(A.rglob('*')):
 if p.is_file():add('attempt001/'+p.relative_to(A).as_posix(),p)
source=json.loads((A/'SOURCE_INITIAL.json').read_bytes());assert source==json.loads((A/'SOURCE_FINAL.json').read_bytes())
for name,row in source['files'].items():
 p=H/'source'/name;assert pin(p.read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')} and physical(p)==row['physical'];add('source/'+name,p)
frozen=json.loads((A/'FROZEN_INITIAL.json').read_bytes());assert frozen==json.loads((A/'FROZEN_FINAL.json').read_bytes())
host=json.loads((H/'HOST_INTERPRETER.json').read_bytes());frozen_rows=[];excluded=[]
for index,(path,row) in enumerate(sorted(frozen['files'].items())):
 p=Path(path);b=p.read_bytes();assert pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')} and physical(p)==row['physical']
 if path==host['path']:
  assert row['observation_kind']=='fixed-configured-host-interpreter'
  excluded.append({'original_path':path,'reason':'configured non-project runtime binary; full bytes and physical record re-read, declaration retained, no executed-code attestation',**row});continue
 name='frozen/'+str(index).zfill(3)+'/'+p.name;add(name,p);frozen_rows.append({'original_path':path,'archive_path':name,**row})
assert len(source['files'])==155 and len(frozen['files'])==120 and len(frozen_rows)==119 and len(excluded)==1
for root in ('native-readback-v1','normal-integration-v2','safecore-original'):
 for p in sorted((P/root).rglob('*')):
  if p.is_file():add('support/'+p.relative_to(P).as_posix(),p)
for name in ('NATIVE_FIRST_TOOL.json','NATIVE_FINAL_TOOL.json','NATIVE_FROZEN_READER_TOOL.json','NATIVE_PREPARATION_TOOL.json',
 'read_frozen_experiment.py','FROZEN_EXPERIMENT_READBACK.json','prepare_module_readback.py','prepare_module_readback_v2.py','prepare_module_readback_v3.py',
 'MODULE_READER_PREPARATION_V1_FAILURE.json','MODULE_READER_PREPARATION_V2_FAILURE.json','check_safecore_domain.py','check_safecore_domain_v2.py',
 'SAFECORE_DOMAIN_DATA_READER_V1_FAILURE.json','prepare_normal_route_v2.py','seal_native_originals.py','NATIVE_READBACK_TOOL.json','SAFECORE_DOMAIN_V2_TOOL.json'):
 add('support/'+name,P/name)
members['FROZEN_INPUTS.json']=(wire(frozen_rows),stat.S_IFREG|0o600)
members['CONFIGURED_RUNTIME_EXCLUSION.json']=(wire(excluded),stat.S_IFREG|0o600)
manifest={'schema':'hepta.audit.private-header128-native-originals.v1','member_count':len(members),'expanded_bytes':sum(len(x[0]) for x in members.values()),
 'members':[{'path':name,'pin':pin(raw),'mode':oct(mode)} for name,(raw,mode) in sorted(members.items())],
 'actual_component_calls':5,'actual_phases':7,'all_owned_frozen_inputs':119,'all_source_files':155,
 'configured_runtime_binary_excluded_count':1,'runtime_full_readback_and_declaration_retained':True,
 'scope':'sole isolated module experiment; final ELF data only; no normal component-production, whole-source cold or release qualification'}
(D/'MANIFEST.json').write_bytes(wire(manifest));target=D/'ORIGINALS.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,(raw,mode) in sorted(members.items()):
  i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=mode<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,raw,compresslevel=9)
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None and z.namelist()==sorted(members)
 for i in z.infolist():
  raw,mode=members[i.filename];assert z.read(i)==raw and i.file_size==len(raw) and i.external_attr>>16==mode
data=target.read_bytes();parts=[]
for index,off in enumerate(range(0,len(data),3<<20)):
 b=data[off:off+(3<<20)];p=D/('ORIGINALS.zip.part'+str(index).zfill(2));p.write_bytes(b);p.chmod(0o600);parts.append({'path':p.name,'offset':off,**pin(b)})
assert b''.join((D/x['path']).read_bytes() for x in parts)==data
result={'schema':'hepta.audit.private-header128-native-custody-readback.v1','status':'COMPLETE_NATIVE_ORIGINALS_CAPSULE_PASS','zip':pin(data),
 'manifest':pin((D/'MANIFEST.json').read_bytes()),'parts':parts,'member_count':len(members),'expanded_bytes':manifest['expanded_bytes'],
 'source_files':155,'owned_frozen_inputs':119,'runtime_binary_excluded':1,'runtime_declared_and_fully_read':True,
 'actual_phases':7,'actual_component_calls':5,'native_calls_during_custody':0,'project_imports':0,'target_executed':False}
(D/'READBACK.json').write_bytes(wire(result));print(json.dumps(result,sort_keys=True))
