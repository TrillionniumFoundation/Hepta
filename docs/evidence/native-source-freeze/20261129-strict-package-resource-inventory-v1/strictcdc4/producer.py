from pathlib import Path
import hashlib,io,json,os,stat,sys,tarfile,time,traceback
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5')
O=W/'strictcdc4-complete-evidence-v1';O.mkdir(mode=0o700)
(O/'producer.py').write_text(sys.argv[1])
ROOTS={'cdc4':W/'strictcdc4-complete-failure-readback-v1','candidate':W/'strict-package-resource-inventory-v1'}
CAS=O/'cas';CAS.mkdir(mode=0o700);CHUNK=64<<20
HEAD='cdc4f9a918436ed06ae6a1c92ff21dbb7016f629'
TREE='8b5e5e19108389cb173b7add1d191ba2618c53b6'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
ARCHIVES={
'cdc4/originals.tar.gz':{
 'bytes':693647628,'sha256':'17bdc17f43056cda0abb9b62c944cc44134f80dc81695de31685976bdcec8e4f',
 'index_path':ROOTS['cdc4']/'manifest.json',
 'index_sha256':'2fc9ee7524fa56d57854d81426829f1e38c0d71b33c8aca64b540e68dc5714ea','prefix':'originals/'}
}
indexes={};lookup={}
for key,a in ARCHIVES.items():
 raw=a['index_path'].read_bytes();assert sha(raw)==a['index_sha256']
 j=json.loads(raw);indexes[key]=j
 for name,row in j['files'].items():
  if row['kind']=='file':
   lookup.setdefault((row['bytes'],row['sha256']),[]).append({'archive':key,'member':a['prefix']+name})
cas={};records={};before={};directories={};began=time.monotonic()
for alias,root in ROOTS.items():
 assert root.is_dir() and not root.is_symlink()
 for d,ds,fs in os.walk(root,followlinks=False):
  ds.sort();fs.sort();directory=Path(d);di=directory.lstat()
  assert stat.S_ISDIR(di.st_mode)
  relative=directory.relative_to(root).as_posix();dn=alias if relative=='.'else alias+'/'+relative
  directories[dn]={'mode':stat.S_IMODE(di.st_mode),'original_path':str(directory)}
  for name in ds:assert not (directory/name).is_symlink()
  for name in fs:
   p=directory/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
   rel=alias+'/'+p.relative_to(root).as_posix();before[rel]=identity(s)
   h=hashlib.sha256()
   with p.open('rb')as f:
    assert identity(os.fstat(f.fileno()))==before[rel]
    while raw:=f.read(1<<20):h.update(raw)
    assert identity(os.fstat(f.fileno()))==before[rel]
   assert identity(p.lstat())==before[rel]
   records[rel]={'original_path':str(p),'bytes':s.st_size,'sha256':h.hexdigest(),'mode':stat.S_IMODE(s.st_mode),'physical_identity':before[rel]}
assert len(records)==83 and sum(r['bytes'] for r in records.values())==1304054293
for rel,row in records.items():
 p=Path(row['original_path']);pair=(row['bytes'],row['sha256'])
 if row['bytes']>8<<20 and rel not in ARCHIVES:
  assert pair in lookup,('large original has no complete retained archive member',rel)
  choices=lookup[pair];preferred=[x for x in choices if x['archive'].split('/')[0]==rel.split('/')[0]]
  content={'kind':'complete_archive_member',**(preferred or choices)[0]}
 else:
  parts=[]
  with p.open('rb')as f:
   assert identity(os.fstat(f.fileno()))==before[rel]
   while raw:=f.read(CHUNK):
    key=sha(raw);size=len(raw);destination=CAS/key
    if key not in cas:
     with destination.open('xb')as out:out.write(raw)
     destination.chmod(0o400)
     cas[key]={'bytes':size,'sha256':key,'mode':0o400}
    else:assert cas[key]['bytes']==size
    parts.append({'sha256':key,'bytes':size})
   assert identity(os.fstat(f.fileno()))==before[rel]
  content={'kind':'exact_parts','parts':parts}
 assert identity(p.lstat())==before[rel]
 row['content']=content
for key,a in ARCHIVES.items():
 assert {k:records[key][k]for k in ('bytes','sha256')}=={k:a[k]for k in ('bytes','sha256')}
 assert records[key]['content']['kind']=='exact_parts'
manifest={'schema':'hepta.qa.strictcdc4-complete-originals-and-resource-inventory.v1','source_head':HEAD,'source_tree':TREE,
 'qualification_status':'CDC4_SAME_SOURCE_COLD_PASS_THEN_PEP517_BASE_WHEEL_FAIL_CANDIDATE_SOURCE52_AND_BASE_WHEEL_COMPONENT_PASS',
 'whole_wheel_qualified':False,'machine112_qualified':False,'native_execution_performed_by_this_capture':False,
 'roots':{k:str(v)for k,v in ROOTS.items()},'files':records,'directories':directories,'cas':cas,
 'archives':{k:{'bytes':a['bytes'],'sha256':a['sha256'],'index_sha256':a['index_sha256'],'prefix':a['prefix']}for k,a in ARCHIVES.items()},
 'total_files':len(records),'total_raw_bytes':sum(x['bytes']for x in records.values()),
 'derived_large_records':sum(x['content']['kind']=='complete_archive_member'for x in records.values()),
 'all_original_files_remain':True,'source_dependency':'Complete actual 9569 input manifest plus immutable original cdc4 normal Git tree; candidate five-file changes are separately captured and have only source52 and original base-wheel component qualification.'}
manifest_raw=enc(manifest);(O/'manifest.json').write_bytes(manifest_raw)
for key,row in cas.items():
 p=CAS/key;assert stat.S_IMODE(p.stat().st_mode)==0o400 and p.stat().st_size==row['bytes']and digest(p)==key
class PartStream:
 def __init__(self,parts):
  self.parts=iter(parts);self.f=None;self.h=hashlib.sha256();self.n=0
 def read(self,n=-1):
  if n<0:
   blocks=[]
   while b:=self.read(1<<20):blocks.append(b)
   return b''.join(blocks)
  out=[]
  while n:
   if self.f is None:
    try:r=next(self.parts)
    except StopIteration:break
    self.f=(CAS/r['sha256']).open('rb')
   b=self.f.read(n)
   if not b:self.f.close();self.f=None;continue
   out.append(b);self.h.update(b);self.n+=len(b);n-=len(b)
  return b''.join(out)
 def close(self):
  if self.f is not None:self.f.close();self.f=None
member_pins={}
for key,a in ARCHIVES.items():
 expected={a['prefix']+name:row for name,row in indexes[key]['files'].items()}
 if a['prefix']:
  mr=a['index_path'].read_bytes();ar=(ROOTS['cdc4']/'archive-observer.py').read_bytes()
  expected.update({'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(mr),'sha256':sha(mr)},
                   'ARCHIVE_OBSERVER.py':{'kind':'file','mode':0o400,'bytes':len(ar),'sha256':sha(ar)}})
 stream=PartStream(records[key]['content']['parts']);seen=set();total=0
 try:
  with tarfile.open(fileobj=stream,mode='r|gz')as tf:
   for m in tf:
    name=m.name.rstrip('/')if m.isdir()else m.name
    assert name in expected and name not in seen,(key,name);seen.add(name);e=expected[name]
    assert m.mode==e['mode'],(key,name,'mode')
    if e['kind']=='directory':assert m.isdir()
    elif e['kind']=='symlink':assert m.issym()and m.linkname==e['target']
    else:
     assert m.isfile()and m.size==e['bytes'];h=hashlib.sha256();n=0;f=tf.extractfile(m)
     while b:=f.read(1<<20):h.update(b);n+=len(b)
     assert n==e['bytes']and h.hexdigest()==e['sha256'],(key,name)
     member_pins[(key,name)]={'bytes':n,'sha256':h.hexdigest()};total+=n
  while stream.read(1<<20):pass
  assert seen==set(expected)and stream.n==a['bytes']and stream.h.hexdigest()==a['sha256']
 finally:stream.close()
 print('COMPLETE_RECONSTRUCTED_ARCHIVE_READBACK',key,len(seen),total,flush=True)
for rel,row in records.items():
 content=row['content']
 if content['kind']=='complete_archive_member':
  assert member_pins[(content['archive'],content['member'])]=={k:row[k]for k in('bytes','sha256')},rel
 else:
  h=hashlib.sha256();n=0
  for r in content['parts']:
   raw=(CAS/r['sha256']).read_bytes();assert len(raw)==r['bytes']and sha(raw)==r['sha256'];h.update(raw);n+=len(raw)
  assert n==row['bytes']and h.hexdigest()==row['sha256'],rel
 p=Path(row['original_path']);assert identity(p.lstat())==before[rel]and digest(p)==row['sha256']and identity(p.lstat())==before[rel],rel
assert (O/'manifest.json').read_bytes()==manifest_raw
readback={'schema':'hepta.qa.strictcdc4-originals-cas-readback.v1','status':'COMPLETE_CUSTODY_PASS_PRODUCT_FAILURES_UNCHANGED',
 'source_head':HEAD,'files':len(records),'raw_bytes':manifest['total_raw_bytes'],
 'manifest_sha256':sha((O/'manifest.json').read_bytes()),'cas_objects':len(cas),'cas_bytes':sum(v['bytes']for v in cas.values()),
 'archive_members_verified':len(member_pins),'derived_large_records':manifest['derived_large_records'],
 'all_original_file_bytes_modes_identities_unchanged':True,'native_execution':False,
 'whole_wheel_qualified':False,'machine112_qualified':False,'seconds':time.monotonic()-began}
(O/'readback.json').write_bytes(enc(readback))
print(json.dumps(readback,sort_keys=True),flush=True)

source=json.loads((ROOTS['cdc4']/'selected-originals/incoming-cdc4/source-manifest.json').read_bytes())
print("SOURCE_MANIFEST_SHAPE",json.dumps({"type":type(source).__name__,"keys":list(source)[:30],"files_type":type(source.get("files")).__name__ if isinstance(source,dict) else None,"sample":next(iter(source.get("files",{}).items())) if isinstance(source,dict) and isinstance(source.get("files"),dict) else None},sort_keys=True))
