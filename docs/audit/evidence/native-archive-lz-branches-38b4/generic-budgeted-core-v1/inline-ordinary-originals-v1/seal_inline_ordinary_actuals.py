"""Seal already completed ordinary observations and immutable inputs as data only."""
from pathlib import Path
import base64,hashlib,json,os,stat,zipfile,time
P=Path('/tmp/hia-generic-budgeted-core-001')
ROOT=P/'inline-ordinary-v1'
OUT=P/'inline-ordinary-custody-v1'
OUT.mkdir(mode=0o700)
started=time.monotonic_ns()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def raw(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 b=p.read_bytes();assert stamp(s)==stamp(p.lstat()) and len(b)==s.st_size
 return b,s
def wire(j):return (json.dumps(j,sort_keys=True,indent=2)+'\n').encode()
def save(p,b):
 with p.open('xb') as f:f.write(b)
summary=json.loads((P/'inline-ordinary-readback-v1/READBACK.json').read_bytes());assert summary['passed'] is True
items={}; captured={}
def add(p,name):
 assert name not in items and not name.startswith('/') and '..' not in Path(name).parts
 b,s=raw(p);items[name]=(b,s.st_mode)
 captured[str(p)]={'physical':stamp(s),'pin':pin(b),'member':name}
for case in ['original','candidate']:
 d=ROOT/case;cfg=json.loads((d/'INPUTS.json').read_bytes());result=json.loads((d/'attempt001/RESULT.json').read_bytes())
 assert result['success'] is True and result['completed_native_component_calls']==1
 review=json.loads((P/'inline-ordinary-readback-v1'/case/'ACTUAL_READBACK.json').read_bytes())
 assert review['original_result']==pin((d/'attempt001/RESULT.json').read_bytes())
 for path in sorted((d/'attempt001').rglob('*')):
  if path.is_dir():assert not path.is_symlink();continue
  add(path,case+'/attempt001/'+path.relative_to(d/'attempt001').as_posix())
 for path in sorted(d.iterdir()):
  if path.is_file():add(path,case+'/observer/'+path.name)
 add(P/'inline-ordinary-readback-v1'/case/'ACTUAL_READBACK.json',case+'/ACTUAL_READBACK.json')
source=Path(cfg['source_root'])
for rel,e in cfg['source_files'].items():
 p=source/rel;b,s=raw(p)
 assert pin(b)=={k:e[k] for k in ('bytes','sha256','git_blob')} and stat.S_IMODE(s.st_mode)==e['mode']
 add(p,'source/'+rel)
frozen={}
for case in ['original','candidate']:
 rows=json.loads((ROOT/case/'attempt001/FROZEN_INITIAL.json').read_bytes())
 assert rows['errors']=={}
 for path,r in rows['files'].items():
  if path in frozen:assert frozen[path]==r
  frozen[path]=r
host=[]
restoration={}
for path,r in sorted(frozen.items()):
 p=Path(path);b,s=raw(p)
 assert pin(b)=={k:r[k] for k in ('bytes','sha256','git_blob')}
 assert stamp(s)==r['physical'] and stat.S_IMODE(s.st_mode)==r['mode']
 if r.get('observation_kind')=='fixed-configured-host-interpreter':
  host.append({'path':path,'record':r});continue
 if path not in captured:add(p,'frozen/'+str(len(restoration)).zfill(3)+'-'+p.name)
 restoration[path]={'member':captured[path]['member'],'record':r}
assert len(host)==1
for p in sorted((P/'inline-ordinary-reader-v1').iterdir()):
 if p.is_file():add(p,'readers-and-binding/'+p.name)
for rel in ('SOURCE_COMMIT.json','SOURCE_FILES.json','SOURCE_ADDITIONS.json','SOURCE_STATIC.json','SELECTOR.diff','SELECTOR_REPLACEMENTS.json','CLI.diff','PUBLIC_SOURCE_READBACK.json','OBSERVATIONS_FROZEN.json'):
 add(ROOT/rel,'source-binding/'+rel)
add(P/'inline-ordinary-readback-v1/READBACK.json','readers-and-binding/READBACK.json')
for rel in ('INLINE_ORDINARY_EXECUTION_TOOL_RECORDS.json','INLINE_ORDINARY_READBACK_TOOL.json','INLINE_FULL_PUBLISHED.json'):
 add(P/rel,'readers-and-binding/'+rel)
for p in sorted((P/'inline-ordinary-peer-receipts').iterdir()):
 if p.is_file():add(p,'peers/'+p.name)
add(Path(__file__),'readers-and-binding/seal_originals.py')
items['FROZEN_INPUTS.json']=(wire(restoration),stat.S_IFREG|0o600)
items['CONFIGURED_RUNTIME_EXCLUSION.json']=(wire({'runtime':host,'complete_runtime_bytes_checked':True,'runtime_copied':False,'executed_python_code_attested':False}),stat.S_IFREG|0o600)
manifest={'schema':'hepta.audit.generic-inline-ordinary-capsule.v1','member_count':len(items),
 'expanded_bytes':sum(len(b) for b,m in items.values()),'actual_ordinary_calls':2,'actual_phases':6,
 'original_observation_members':106,'source_files':172,'owned_frozen_files':len(restoration),
 'configured_runtime_excluded':1,'normal_component_production_or_cold_claimed':False,
 'members':[{'path':n,'pin':pin(b),'mode':oct(m)} for n,(b,m) in sorted(items.items())]}
save(OUT/'MANIFEST.json',wire(manifest))
with zipfile.ZipFile(OUT/'ORIGINALS.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,(b,mode) in sorted(items.items()):
  info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=mode<<16;info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,b)
with zipfile.ZipFile(OUT/'ORIGINALS.zip') as z:
 assert z.testzip() is None and z.namelist()==sorted(items)
 for info in z.infolist():
  b,mode=items[info.filename];assert z.read(info)==b and info.external_attr>>16==mode
for path,r in captured.items():
 b,s=raw(Path(path));assert pin(b)==r['pin'] and stamp(s)==r['physical']
archive=(OUT/'ORIGINALS.zip').read_bytes();parts=[]
for i,off in enumerate(range(0,len(archive),393216)):
 b=archive[off:off+393216];encoded=base64.b64encode(b)+b'\n';p=OUT/('ORIGINALS.zip.part'+str(i).zfill(3)+'.base64');save(p,encoded);parts.append({'path':p.name,'offset':off,'raw':pin(b),'encoded':pin(encoded)})
assert b''.join(base64.b64decode((OUT/x['path']).read_bytes()) for x in parts)==archive
result={'schema':'hepta.audit.generic-inline-ordinary-custody-readback.v1','passed':True,
 'zip':pin(archive),'manifest':pin((OUT/'MANIFEST.json').read_bytes()),'parts':parts,
 'members':len(items),'expanded_bytes':manifest['expanded_bytes'],'source_files':172,
 'original_observation_members':106,'owned_frozen_files':len(restoration),
 'all_files_complete_crc_pin_mode_and_physical_readback':True,
 'project_imports':0,'new_product_calls':0,'elapsed_ns':time.monotonic_ns()-started}
save(OUT/'READBACK.json',wire(result));print(json.dumps(result,sort_keys=True))

