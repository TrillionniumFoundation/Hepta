import os,sys,pathlib,json,hashlib,stat,time,tarfile,traceback,shutil,io
from compression import zstd
os.umask(0o077)
ROOT=pathlib.Path('/home/qian-qi/HeptaRuntimeTasks/hia-bootstrap-store-session-20261203-2c4ada-v1')
OUT=ROOT.parent/'hia-bootstrap-store-session-evidence-20261203-2c4ada-v1';OUT.mkdir(mode=0o700)
observer=sys.stdin.buffer.read();assert hashlib.sha256(observer).hexdigest()==sys.argv[-1];(OUT/'archive-observer.py').write_bytes(observer)
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
REPORT={'schema':'hia.bootstrap-store-session.complete-evidence-archive.v1','status':'HOLD','passed':False,'new_native_calls':0,'source_commit':'11c9ddb3cb57cc339a2252a766077cb2efcd8618','source_tree':'c9cbf502cec10483409ce6d8a6c27c5b7919a879','scope':'All existing task outputs, explicit eight-file source delta, and selected original durable job records. The unchanged full Git clone is referenced, not duplicated. No extraction or native execution. Original failures remain unchanged.','excluded_task_directory':'source','common_campaign_qualified':False,'original_aggregate_owner_passed':False,'observer':{'bytes':len(observer),'sha256':hashlib.sha256(observer).hexdigest()}}
START=time.monotonic();entries=[]
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save(path,obj):
 with path.open('xb') as f:f.write((json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode());f.flush();os.fsync(f.fileno())
def ident(path):return [getattr(path.lstat(),k) for k in FIELDS]
def add(path,name):
 assert name and not name.startswith('/') and all(p not in ('','..','.') for p in name.split('/'))
 q=path.lstat();kind='file' if stat.S_ISREG(q.st_mode) else 'directory' if stat.S_ISDIR(q.st_mode) else 'symlink' if stat.S_ISLNK(q.st_mode) else 'unsupported'
 assert kind!='unsupported',(str(path),q.st_mode)
 assert q.st_uid==os.geteuid(),str(path)
 row={'path':name,'physical':str(path),'kind':kind,'mode':stat.S_IMODE(q.st_mode),'identity':ident(path),'uid':q.st_uid,'gid':q.st_gid,'mtime_seconds':q.st_mtime_ns//1000000000}
 if kind=='symlink':
  target=os.readlink(path);row['link_target']=target
  resolved=(path.parent/target).absolute() if not os.path.isabs(target) else pathlib.Path(target)
  assert resolved.is_relative_to(ROOT),('negative fixture symlink escapes this task',str(path),target)
 if kind=='file':row['bytes']=q.st_size
 entries.append(row)
class WriteHash:
 def __init__(self,output):self.output=output;self.digest=hashlib.sha256();self.count=0
 def write(self,data):n=self.output.write(data);assert n==len(data);self.digest.update(data);self.count+=n;return n
 def flush(self):self.output.flush()
class FileHash:
 def __init__(self,source):self.source=source;self.digest=hashlib.sha256();self.count=0
 def read(self,n=-1):
  raw=self.source.read(n);self.digest.update(raw);self.count+=len(raw);return raw
def unchanged(rows):
 for row in rows:
  p=pathlib.Path(row['physical']);assert ident(p)==row['identity'],row['physical']
  if row['kind']=='symlink':assert os.readlink(p)==row['link_target']
def stream_sha(path):
 h=hashlib.sha256();n=0
 with path.open('rb') as f:
  while data:=f.read(1024*1024):h.update(data);n+=len(data)
 return {'bytes':n,'sha256':h.hexdigest()}
try:
 # Everything below this task root is quiescent; original source checkout is
 # excluded explicitly and exact changed inputs are saved separately.
 add(ROOT,'task')
 for base,dirs,files in os.walk(ROOT,topdown=True,followlinks=False):
  base=pathlib.Path(base)
  if base==ROOT:dirs[:]=[d for d in dirs if d!='source']
  dirs.sort();files.sort()
  for name in dirs+files:
   path=base/name;add(path,'task/'+path.relative_to(ROOT).as_posix())
 freeze_path=ROOT/'source-freeze-v1/REPORT.json';freeze_raw=freeze_path.read_bytes();assert hashlib.sha256(freeze_raw).hexdigest()=='aca1d399d830f639128e439c9e4d4561e748b2a7970d19eecbf60613d03b9cc5'
 freeze=json.loads(freeze_raw);assert freeze['passed'] is True and len(freeze['files'])==8
 for row in freeze['files']:
  path=ROOT/'source'/row['path'];raw=path.read_bytes()
  assert pin(raw)=={'bytes':row['bytes'],'sha256':row['sha256']}
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
  add(path,'source-delta/'+row['path'])
 # All selected jobs belong to this lane and have no account credentials in
 # their requests. Native calls/receipts are separately preserved in task/.
 jobs=['1a23d18e2a4','1a23d21d12a-e37d-6339','1a23d228972-e37d-6345','1a23d2342a3-e37d-6350','1a23d1dc3df-e37d-6304','1a23d23ae28-e37d-6355','1a23d2b6585-e37d-63b9','1a23d323d3e-e37d-6410','1a23d337954-e37d-6419','1a23d37f21b-e37d-6438','1a23d3a15ae-e37d-6448','1a23d3bbeb1-e37d-645c','1a23d3dbc58-e37d-6474','1a23d3e3a27-e37d-647a','1a23d46e312-e37d-64cd','1a23d47e182-e37d-64d9','1a23d49629a-e37d-64e9','1a23d4ef5a5-e37d-6536','1a23d50d5f5-e37d-654c']
 jobroot=pathlib.Path('/home/qian-qi/.local/state/hepta-runtime-mac-worker/jobs');selected=[]
 allowed={'request.json','stdin.bin','stdout.log','stderr.log','exit.json','witness.json','native-exit.json','started.json','child.json','owner-intent.json','start.json'}
 for jid in jobs:
  candidates=[p for p in jobroot.glob(jid+'*') if p.is_dir()];assert len(candidates)==1,(jid,len(candidates));d=candidates[0]
  req=d/'request.json';request=json.loads(req.read_bytes())
  assert not request.get('env') or set(request['env']).issubset({'LD_LIBRARY_PATH','TMPDIR'}),'unexpected environment in request'
  found=[]
  for p in sorted(d.iterdir()):
   if p.name in allowed and p.is_file():add(p,'durable-jobs/'+d.name+'/'+p.name);found.append(p.name)
  assert 'request.json' in found
  selected.append({'job_id':d.name,'files':found})
 add(OUT/'archive-observer.py','observer/archive-observer.py')
 entries.sort(key=lambda r:r['path']);assert len({r['path'] for r in entries})==len(entries)
 logical=sum(r.get('bytes',0) for r in entries);disk=shutil.disk_usage(OUT)
 assert disk.free>logical+len(entries)*4096+(32<<20),('insufficient private archive headroom',disk.free,logical)
 REPORT['disk_before']={'free':disk.free,'total':disk.total};REPORT['logical_file_bytes']=logical
 REPORT['selected_durable_jobs']=selected
 print(json.dumps({'phase':'inventory','nodes':len(entries),'logical_file_bytes':logical,'disk_free':disk.free}),flush=True)
 archive=OUT/'originals.tar.zst'
 with archive.open('xb') as physical:
  with zstd.ZstdFile(physical,mode='wb',level=3) as compressed:
   writer=WriteHash(compressed)
   with tarfile.open(fileobj=writer,mode='w|',format=tarfile.PAX_FORMAT) as tf:
    for row in entries:
     path=pathlib.Path(row['physical']);assert ident(path)==row['identity']
     ti=tarfile.TarInfo(row['path']);ti.mode=row['mode'];ti.uid=row['uid'];ti.gid=row['gid'];ti.mtime=row['mtime_seconds']
     if row['kind']=='directory':ti.type=tarfile.DIRTYPE;ti.size=0;tf.addfile(ti)
     elif row['kind']=='symlink':ti.type=tarfile.SYMTYPE;ti.linkname=row['link_target'];ti.size=0;tf.addfile(ti)
     else:
      ti.type=tarfile.REGTYPE;ti.size=row['bytes']
      fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
      try:
       assert [getattr(os.fstat(fd),k) for k in FIELDS]==row['identity']
       with os.fdopen(os.dup(fd),'rb') as original:
        reader=FileHash(original);tf.addfile(ti,reader);assert reader.count==row['bytes'];row['sha256']=reader.digest.hexdigest()
       assert [getattr(os.fstat(fd),k) for k in FIELDS]==row['identity']
      finally:os.close(fd)
     assert ident(path)==row['identity']
   REPORT['decoded_tar']={'bytes':writer.count,'sha256':writer.digest.hexdigest()}
  physical.flush();os.fsync(physical.fileno())
 unchanged(entries)
 REPORT['archive']=stream_sha(archive)
 index={'schema':'hia.bootstrap-store-session.original-evidence-index.v1','source_commit':REPORT['source_commit'],'source_tree':REPORT['source_tree'],'archive':REPORT['archive'],'decoded_tar':REPORT['decoded_tar'],'files':entries,'scope':REPORT['scope']}
 save(OUT/'INDEX.json',index);REPORT['index']=stream_sha(OUT/'INDEX.json')
 byname={r['path']:r for r in entries};seen=set();file_count=0;filebytes=0
 # Stream through the complete compressed archive and every member. No symlink
 # is followed and no archived code or executable is run.
 with zstd.ZstdFile(archive,mode='rb') as decoded:
  stream=FileHash(decoded)
  with tarfile.open(fileobj=stream,mode='r|') as tf:
   for item in tf:
    name=item.name.rstrip('/');assert name not in seen and name in byname,name;seen.add(name);row=byname[name]
    assert item.mode==row['mode'] and item.uid==row['uid'] and item.gid==row['gid'] and item.mtime==row['mtime_seconds'],name
    if row['kind']=='directory':assert item.isdir() and item.size==0
    elif row['kind']=='symlink':assert item.issym() and item.linkname==row['link_target'] and item.size==0
    else:
     assert item.isfile() and item.size==row['bytes'];f=tf.extractfile(item);sha=hashlib.sha256();count=0
     while block:=f.read(1024*1024):sha.update(block);count+=len(block)
     assert count==row['bytes'] and sha.hexdigest()==row['sha256'],name
     file_count+=1;filebytes+=count
  while tail:=stream.read(1024*1024):assert not tail.strip(b'\0'),'nonzero data after tar end'
  assert {'bytes':stream.count,'sha256':stream.digest.hexdigest()}==REPORT['decoded_tar']
 assert seen==set(byname) and filebytes==logical
 unchanged(entries);assert stream_sha(archive)==REPORT['archive']
 REPORT.update(status='PASS',passed=True,source_inputs_unchanged=True,nodes=len(entries),regular_files=file_count,readback_bytes=filebytes,all_members_full_sha256=True,complete_zstd_eof=True,complete_tar_hash=True,symlinks_recorded_without_following=sum(r['kind']=='symlink' for r in entries))
except BaseException as e:REPORT['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 REPORT['wall_seconds']=time.monotonic()-START;save(OUT/'REPORT.json',REPORT)
 print(json.dumps(REPORT,sort_keys=True),flush=True)
sys.exit(0 if REPORT['passed'] else 1)
