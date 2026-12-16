"""Seal all source-only inputs, outputs and retained failures as ordinary data."""
from pathlib import Path
import hashlib,json,os,stat,time,zipfile
P=Path(__file__).resolve().parent;D=P/'custody';D.mkdir(mode=0o700)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
members={}
for path in sorted(P.rglob('*')):
 if not path.is_file():continue
 rel=path.relative_to(P)
 if rel.parts[0] in ('admission-source','custody'):continue
 assert not path.is_symlink() and '__pycache__' not in rel.parts
 members['task/'+rel.as_posix()]=(path.read_bytes(),path.stat().st_mode)
result=json.loads((P/'admission-attempt001/RESULT.json').read_bytes())
frozen=[]
for i,(path,row) in enumerate(sorted(result['source_before'].items())):
 src=Path(path);raw=src.read_bytes();assert pin(raw)==row['pin']
 name='frozen/'+str(i).zfill(3)+'/'+src.name
 assert name not in members;members[name]=(raw,src.stat().st_mode)
 frozen.append({'original_path':path,'archive_path':name,'pin':row['pin'],'observed_physical':row['physical']})
mapping=(json.dumps(frozen,sort_keys=True,indent=2)+'\n').encode()
members['FROZEN_INPUTS.json']=(mapping,stat.S_IFREG|0o600)
manifest={'schema':'hepta.audit.private-header-core128-capsule.v1','member_count':len(members),
 'expanded_bytes':sum(len(x[0]) for x in members.values()),
 'members':[{'path':name,'pin':pin(raw),'mode':oct(mode)} for name,(raw,mode) in sorted(members.items())],
 'scope':'source data only; includes actual result, all 95 frozen input files, all 9 products, source candidates and two actual data-preparation failures'}
with (D/'MANIFEST.json').open('x') as stream:json.dump(manifest,stream,sort_keys=True,indent=2);stream.write('\n')
target=D/'SOURCE_PROFILE_ORIGINALS.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
 for name,(raw,mode) in sorted(members.items()):
  item=zipfile.ZipInfo(name);item.create_system=3;item.external_attr=mode<<16;item.compress_type=zipfile.ZIP_DEFLATED
  archive.writestr(item,raw,compresslevel=9)
with zipfile.ZipFile(target) as archive:
 assert archive.testzip() is None
 assert archive.namelist()==sorted(members)
 for info in archive.infolist():
  raw=archive.read(info);expected,mode=members[info.filename]
  assert raw==expected and info.file_size==len(raw) and info.external_attr>>16==mode
r={'status':'COMPLETE_SOURCE_CAPSULE_READBACK_PASS','zip':pin(target.read_bytes()),
 'manifest':pin((D/'MANIFEST.json').read_bytes()),'members':len(members),
 'expanded_bytes':manifest['expanded_bytes'],'frozen_inputs':len(frozen),
 'source_data_products':len(result['products']),'native_calls':0,'project_imports':0}
(D/'CAPSULE_READBACK.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print(json.dumps(r,sort_keys=True))
