"""Seal the sole generic-capacity component observation as data; do not execute any product."""
from pathlib import Path
import base64,hashlib,json,stat,zipfile
P=Path(__file__).resolve().parent;H=P/'inline-native-v1/observation';A=H/'attempt001';D=P/'inline-native-custody';D.mkdir(mode=0o700)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def physical(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
r=json.loads((A/'RESULT.json').read_bytes());reader=json.loads((P/'inline-native-readback-v1/READBACK.json').read_bytes())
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
 p=Path(json.loads((H/'INPUTS.json').read_bytes())['source_root'])/name;assert pin(p.read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')} and physical(p)==row['physical'];add('source/'+name,p)
frozen=json.loads((A/'FROZEN_INITIAL.json').read_bytes());assert frozen==json.loads((A/'FROZEN_FINAL.json').read_bytes())
host=json.loads((H/'HOST_INTERPRETER.json').read_bytes());frozen_rows=[];excluded=[]
for index,(path,row) in enumerate(sorted(frozen['files'].items())):
 p=Path(path);b=p.read_bytes();assert pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')} and physical(p)==row['physical']
 if path==host['path']:
  assert row['observation_kind']=='fixed-configured-host-interpreter'
  excluded.append({'original_path':path,'reason':'configured non-project runtime binary; full bytes and physical record re-read, declaration retained, no executed-code attestation',**row});continue
 name='frozen/'+str(index).zfill(3)+'/'+p.name;add(name,p);frozen_rows.append({'original_path':path,'archive_path':name,**row})
assert len(source['files'])==170 and len(frozen['files'])==142 and len(frozen_rows)==141 and len(excluded)==1
for root in ('inline-native-readback-v1','inline-native-v1/observation/retained'):
 for p in sorted((P/root).rglob('*')):
  if p.is_file():add('support/'+p.relative_to(P).as_posix(),p)
for name in ('INLINE_NATIVE_EXECUTION_TOOL_RECORDS.json','INLINE_NATIVE_READBACK_TOOL.json',
 'prepare_inline_native.py','inline_native_source_verifier.py','INLINE_MONOLITHIC_CAPACITY_BOUNDARY.json','seal_inline_native_originals.py'):
 add('support/'+name,P/name)
members['FROZEN_INPUTS.json']=(wire(frozen_rows),stat.S_IFREG|0o600)
members['CONFIGURED_RUNTIME_EXCLUSION.json']=(wire(excluded),stat.S_IFREG|0o600)
manifest={'schema':'hepta.audit.generic-inline-compiler-native-originals.v1','member_count':len(members),'expanded_bytes':sum(len(x[0]) for x in members.values()),
 'members':[{'path':name,'pin':pin(raw),'mode':oct(mode)} for name,(raw,mode) in sorted(members.items())],
 'actual_component_calls':5,'actual_phases':7,'all_owned_frozen_inputs':141,'all_source_files':170,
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
for index,off in enumerate(range(0,len(data),393216)):
 b=data[off:off+393216];encoded=base64.b64encode(b)+b'\n';p=D/('ORIGINALS.zip.part'+str(index).zfill(3)+'.base64');p.write_bytes(encoded);p.chmod(0o600);parts.append({'path':p.name,'offset':off,'raw':pin(b),'encoded':pin(encoded)})
assert b''.join(base64.b64decode((D/x['path']).read_bytes()) for x in parts)==data
result={'schema':'hepta.audit.generic-inline-compiler-native-custody-readback.v1','status':'COMPLETE_NATIVE_ORIGINALS_CAPSULE_PASS','zip':pin(data),
 'manifest':pin((D/'MANIFEST.json').read_bytes()),'parts':parts,'member_count':len(members),'expanded_bytes':manifest['expanded_bytes'],
 'source_files':170,'owned_frozen_inputs':141,'runtime_binary_excluded':1,'runtime_declared_and_fully_read':True,
 'actual_phases':7,'actual_component_calls':5,'native_calls_during_custody':0,'project_imports':0,'target_executed':False,'transport_encoding':'ordered independent base64 ASCII parts; raw chunks 393216 bytes'}
(D/'READBACK.json').write_bytes(wire(result));print(json.dumps(result,sort_keys=True))
