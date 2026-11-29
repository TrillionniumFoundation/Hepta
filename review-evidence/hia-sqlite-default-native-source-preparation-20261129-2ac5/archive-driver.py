from pathlib import Path
import hashlib,json,os,stat,tarfile,time
b=Path('/home/qian-qi/hia-strict-native-wheel-343c-rog-20261128-2ac5')
o=b/'sqlite-default-native-preparation-archive-v1';o.mkdir(mode=0o700)
roots={'preparation':b/'sqlite-default-native-source-preparation-v1','migration':b/'sqlite-default-b045-migration-proof','incoming':b/'incoming-sqlite-default-2d9b'}
def identity(info):return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns,info.st_mode,info.st_nlink)
def take(p):
 before=p.lstat();assert stat.S_ISREG(before.st_mode)and before.st_nlink==1 and p.resolve(strict=True)==p
 raw=p.read_bytes();assert identity(p.lstat())==identity(before)and len(raw)==before.st_size
 return raw,stat.S_IMODE(before.st_mode),identity(before)
start=time.monotonic();records={};physical={}
for prefix,root in roots.items():
 for p in sorted(root.rglob('*')):
  if p.is_dir():continue
  raw,mode,ident=take(p);n=prefix+'/'+p.relative_to(root).as_posix()
  records[n]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':mode};physical[n]=(p,ident)
manifest=(json.dumps(records,sort_keys=True,indent=2)+'\n').encode();(o/'manifest.json').write_bytes(manifest)
with tarfile.open(o/'complete.tar.gz','x:gz',compresslevel=1)as archive:
 for name,row in records.items():
  p,ident=physical[name];assert identity(p.lstat())==ident
  info=tarfile.TarInfo(name);info.size=row['bytes'];info.mode=row['mode'];info.mtime=int(p.stat().st_mtime)
  with p.open('rb')as stream:archive.addfile(info,stream)
  assert identity(p.lstat())==ident
read=set()
with tarfile.open(o/'complete.tar.gz','r|gz')as archive:
 for item in archive:
  assert item.isfile()and item.name in records and item.name not in read
  row=records[item.name];assert item.size==row['bytes']and item.mode==row['mode']
  raw=archive.extractfile(item).read();assert hashlib.sha256(raw).hexdigest()==row['sha256'];read.add(item.name)
assert read==set(records)
for p,ident in physical.values():assert identity(p.lstat())==ident
sha=hashlib.sha256()
with(o/'complete.tar.gz').open('rb')as f:
 while raw:=f.read(1<<20):sha.update(raw)
report={'status':'COMPLETE_PREPARATION_ARCHIVE_AND_SEQUENTIAL_READBACK_PASS','members':len(records),'logical_bytes':sum(r['bytes']for r in records.values()),'archive':{'bytes':(o/'complete.tar.gz').stat().st_size,'sha256':sha.hexdigest()},'manifest':{'bytes':len(manifest),'sha256':hashlib.sha256(manifest).hexdigest()},'seconds':time.monotonic()-start,'whole_cold_qualified':False,'default_qualified':False}
(o/'result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
