import os,sys,pathlib,json,hashlib,stat,time,tarfile,subprocess,traceback,shutil,io
from compression import zstd
os.umask(0o077)
OUT=pathlib.Path('/Users/qianqi/HeptaRuntimeTasks/hia-bootstrap-store-session-evidence-20261203-2c4ada-v1');OUT.mkdir(mode=0o700)
observer=sys.stdin.buffer.read();assert hashlib.sha256(observer).hexdigest()==sys.argv[-1];(OUT/'independent-observer.py').write_bytes(observer)
SOURCE='/home/qian-qi/HeptaRuntimeTasks/hia-bootstrap-store-session-evidence-20261203-2c4ada-v1'
EXPECTED={
 'originals.tar.zst':(188275123,'807102a93f6bcf871a2b2d28a2b204aecfa1ee8585c7fbacf6de919ea753cb65'),
 'INDEX.json':(3924025,'e72a1ada329d05b86db10141d3ed88b0a963083751af481aa29f4259e3e84a30'),
 'REPORT.json':(4270,'4b68d0e3a72bed8f66c7bdead2fb1b8f7c6c247fb917ef6222dc74c37172fb2c'),
 'archive-observer.py':(10028,'cf01c427ac797757da9a828b51d4b2a26d27402ee17efda8d2b84154cd849f06')}
REPORT={'schema':'hia.bootstrap-store-session.independent-originals-and-lossless-objects.v1','status':'HOLD','passed':False,'new_native_calls':0,'source_commit':'11c9ddb3cb57cc339a2252a766077cb2efcd8618','source_tree':'c9cbf502cec10483409ce6d8a6c27c5b7919a879','producer_physical_stat_independently_rechecked_on_this_host':False,'scope':'Second-host full archive/metadata/member readback, exact original tar reconstruction from deduplicated content, no native execution. ROG physical before/after identity evidence is preserved as producer evidence.','commands':[]}
START=time.monotonic()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def filepin(path):
 sha=hashlib.sha256();n=0
 with path.open('rb') as f:
  while block:=f.read(1024*1024):sha.update(block);n+=len(block)
 return {'bytes':n,'sha256':sha.hexdigest()}
def save(path,v):
 with path.open('xb') as f:f.write((json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode());f.flush();os.fsync(f.fileno())
class ReadHash:
 def __init__(self,f):self.f=f;self.sha=hashlib.sha256();self.n=0
 def read(self,n=-1):
  b=self.f.read(n);self.sha.update(b);self.n+=len(b);return b
class WriteHash:
 def __init__(self,f=None):self.f=f;self.sha=hashlib.sha256();self.n=0
 def write(self,b):
  if self.f is not None:assert self.f.write(b)==len(b)
  self.sha.update(b);self.n+=len(b);return len(b)
 def flush(self):
  if self.f is not None:self.f.flush()
def ti_for(row):
 ti=tarfile.TarInfo(row['path']);ti.mode=row['mode'];ti.uid=row['uid'];ti.gid=row['gid'];ti.mtime=row['mtime_seconds']
 if row['kind']=='directory':ti.type=tarfile.DIRTYPE;ti.size=0
 elif row['kind']=='symlink':ti.type=tarfile.SYMTYPE;ti.linkname=row['link_target'];ti.size=0
 else:ti.type=tarfile.REGTYPE;ti.size=row['bytes']
 return ti
try:
 for name,(size,digest) in EXPECTED.items():
  path=OUT/name;assert not path.exists();at=time.monotonic()
  cmd=['/usr/bin/scp','-B','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ForwardAgent=no','rog:'+SOURCE+'/'+name,str(path)]
  child=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
  (OUT/(name+'.transfer.stdout')).write_bytes(child.stdout);(OUT/(name+'.transfer.stderr')).write_bytes(child.stderr)
  row={'name':name,'argv':cmd,'returncode':child.returncode,'seconds':time.monotonic()-at,'stdout':pin(child.stdout),'stderr':pin(child.stderr)};REPORT['commands'].append(row)
  assert child.returncode==0,(name,child.stderr.decode(errors='replace'))
  q=path.lstat();assert stat.S_ISREG(q.st_mode) and q.st_nlink==1 and not q.st_mode&0o022 and q.st_uid==os.geteuid()
  actual=filepin(path);assert actual=={'bytes':size,'sha256':digest},name;row['pin']=actual
  print(json.dumps({'phase':'transferred',**row},sort_keys=True),flush=True)
 indexraw=(OUT/'INDEX.json').read_bytes();index=json.loads(indexraw)
 producerraw=(OUT/'REPORT.json').read_bytes();producer=json.loads(producerraw)
 assert producer['status']=='PASS' and producer['passed'] is True and producer['new_native_calls']==0
 assert index['archive']==producer['archive'] and index['decoded_tar']==producer['decoded_tar']
 rows=index['files'];byname={r['path']:r for r in rows};assert len(rows)==len(byname)==7014
 objects=OUT/'objects';objects.mkdir(mode=0o700);selected=OUT/'selected';selected.mkdir(mode=0o700)
 seen=set();regular=0;total=0;unique={};selection=[]
 with zstd.ZstdFile(OUT/'originals.tar.zst',mode='rb') as decoded:
  stream=ReadHash(decoded)
  with tarfile.open(fileobj=stream,mode='r|') as tf:
   for member in tf:
    name=member.name.rstrip('/');assert name not in seen and name in byname;seen.add(name);r=byname[name]
    assert member.mode==r['mode'] and member.uid==r['uid'] and member.gid==r['gid'] and member.mtime==r['mtime_seconds'],name
    assert not name.startswith('/') and all(p not in ('','..','.') for p in name.split('/'))
    if r['kind']=='directory':assert member.isdir() and member.size==0
    elif r['kind']=='symlink':assert member.issym() and member.linkname==r['link_target'] and member.size==0
    else:
     assert member.isfile() and member.size==r['bytes'];f=tf.extractfile(member);sha=hashlib.sha256();n=0
     target=objects/r['sha256'];sink=None if r['sha256'] in unique else target.open('xb')
     try:
      while block:=f.read(1024*1024):
       sha.update(block);n+=len(block)
       if sink is not None:sink.write(block)
      if sink is not None:sink.flush();os.fsync(sink.fileno())
     finally:
      if sink is not None:sink.close()
     assert n==r['bytes'] and sha.hexdigest()==r['sha256'],name
     if r['sha256'] in unique:assert unique[r['sha256']]==n
     unique[r['sha256']]=n;regular+=1;total+=n
     if name.startswith('task/') and pathlib.PurePosixPath(name).name=='REPORT.json':
      dest=selected/name;dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700);shutil.copyfile(target,dest)
      raw=dest.read_bytes();assert pin(raw)=={'bytes':n,'sha256':r['sha256']}
      selection.append({'path':name,'file':str(dest),**pin(raw),'git_blob':hashlib.sha1(b'blob '+str(n).encode()+b'\0'+raw).hexdigest()})
  while tail:=stream.read(1024*1024):assert not tail.strip(b'\0')
  assert {'bytes':stream.n,'sha256':stream.sha.hexdigest()}==index['decoded_tar']
 assert seen==set(byname) and regular==6480 and total==1027248044
 # Regenerate the complete original tar stream from each object and exact
 # original path/mode/type/uid/gid/mtime/symlink metadata, checking its full hash.
 rebuilt=WriteHash()
 with tarfile.open(fileobj=rebuilt,mode='w|',format=tarfile.PAX_FORMAT) as tf:
  for r in rows:
   ti=ti_for(r)
   if r['kind']=='file':
    with (objects/r['sha256']).open('rb') as f:tf.addfile(ti,f)
   else:tf.addfile(ti)
 assert {'bytes':rebuilt.n,'sha256':rebuilt.sha.hexdigest()}==index['decoded_tar'],'lossless original tar reconstruction differs'
 REPORT['original_archive']=producer['archive'];REPORT['original_decoded_tar']=index['decoded_tar'];REPORT['original_index']=filepin(OUT/'INDEX.json')
 REPORT['nodes']=len(rows);REPORT['regular_files']=regular;REPORT['logical_bytes']=total
 REPORT['unique_objects']=len(unique);REPORT['unique_object_bytes']=sum(unique.values());REPORT['original_tar_reconstructed_exactly']=True
 package=OUT/'objects.tar.zst';package_rows=[]
 for name,path in [('index/INDEX.json',OUT/'INDEX.json'),('index/PRODUCER-REPORT.json',OUT/'REPORT.json')]:
  package_rows.append((name,path,filepin(path)))
 for digest,size in sorted(unique.items()):package_rows.append(('objects/'+digest,objects/digest,{'bytes':size,'sha256':digest}))
 with package.open('xb') as physical:
  with zstd.ZstdFile(physical,mode='wb',level=5) as compressed:
   writer=WriteHash(compressed)
   with tarfile.open(fileobj=writer,mode='w|',format=tarfile.PAX_FORMAT) as tf:
    for name,path,pinrow in package_rows:
     ti=tarfile.TarInfo(name);ti.mode=0o600;ti.uid=0;ti.gid=0;ti.mtime=0;ti.size=pinrow['bytes'];ti.type=tarfile.REGTYPE
     with path.open('rb') as f:tf.addfile(ti,f)
   package_tar={'bytes':writer.n,'sha256':writer.sha.hexdigest()}
  physical.flush();os.fsync(physical.fileno())
 declared={n:p for n,_,p in package_rows};package_seen=set()
 with zstd.ZstdFile(package,mode='rb') as decoded:
  stream=ReadHash(decoded)
  with tarfile.open(fileobj=stream,mode='r|') as tf:
   for item in tf:
    assert item.name in declared and item.name not in package_seen and item.isfile() and item.mode==0o600 and item.uid==item.gid==item.mtime==0;package_seen.add(item.name)
    sha=hashlib.sha256();n=0;f=tf.extractfile(item)
    while block:=f.read(1024*1024):sha.update(block);n+=len(block)
    assert {'bytes':n,'sha256':sha.hexdigest()}==declared[item.name]
  while tail:=stream.read(1024*1024):assert not tail.strip(b'\0')
  assert {'bytes':stream.n,'sha256':stream.sha.hexdigest()}==package_tar
 assert package_seen==set(declared)
 REPORT['object_package']=filepin(package);REPORT['object_package_tar']=package_tar;REPORT['object_package_members']=len(package_rows)
 REPORT['all_original_members_full_sha256']=True;REPORT['all_object_package_members_full_sha256']=True;REPORT['complete_zstd_eof']=True;REPORT['source_originals_unchanged']=all(filepin(OUT/name)=={'bytes':size,'sha256':digest} for name,(size,digest) in EXPECTED.items())
 assert REPORT['source_originals_unchanged'] is True
 partdir=OUT/'parts';partdir.mkdir(mode=0o700);parts=[]
 with package.open('rb') as f:
  i=0
  while raw:=f.read(3<<20):
   name='objects.part-%03d'%i;path=partdir/name
   with path.open('xb') as target:target.write(raw);target.flush();os.fsync(target.fileno())
   parts.append({'path':'originals/'+name,'file':str(path),**pin(raw),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()});i+=1
 REPORT['parts']=parts
 REPORT.update(status='PASS',passed=True)
except BaseException as e:REPORT['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 REPORT['wall_seconds']=time.monotonic()-START;save(OUT/'INDEPENDENT-READBACK.json',REPORT)
 if REPORT['passed']:
  rp=OUT/'INDEPENDENT-READBACK.json';b=rp.read_bytes();selection.extend(parts);selection.append({'path':'INDEPENDENT-READBACK.json','file':str(rp),**pin(b),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()})
  for name in ('archive-observer.py','independent-observer.py'):
   p=OUT/name;b=p.read_bytes();selection.append({'path':'observers/'+name,'file':str(p),**pin(b),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()})
  save(OUT/'GIT-FILES.json',selection)
 print(json.dumps({k:REPORT.get(k) for k in ('status','passed','error','nodes','regular_files','logical_bytes','unique_objects','unique_object_bytes','original_tar_reconstructed_exactly','object_package','object_package_members','wall_seconds')},sort_keys=True),flush=True)
sys.exit(0 if REPORT['passed'] else 1)
