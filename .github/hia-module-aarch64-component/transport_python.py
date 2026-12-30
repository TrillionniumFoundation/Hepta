"""Transport public setup-python bytes to a private ordinary tool prefix.
Source transport is observational; only the strict private copy is qualified.
This script runs no project imports or tests and does not mutate public tools.
"""
import hashlib,json,os,stat,subprocess,sys,time,traceback
from pathlib import Path
SOURCE=Path(sys.base_prefix).resolve(strict=True)
DEST=Path(sys.argv[1])
META=Path(sys.argv[2]);META.mkdir(mode=0o700)
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
BEGAN=time.monotonic()
def require(v,m):
 if not v:raise ValueError(m)
def stamp(s):return {k:getattr(s,k) for k in FIELDS}
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def ordinary(p):
 p=Path(p);require(p.resolve(strict=True)==p,'private path alias')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);require(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid in (0,os.geteuid()) and not a.st_mode&0o022,'private ordinary guard')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  require(len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(p.stat()),'private file changed')
 finally:os.close(fd)
 return b,{'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(a)}
def save(p,b,mode=0o600):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 rb,ref=ordinary(p);require(rb==b,'private complete readback differs');return ref
def transport_read(p):
 require(p.is_absolute() and p.resolve(strict=True)==p and p.is_relative_to(SOURCE),'source transport escaped prefix')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd)
  require(stat.S_ISREG(a.st_mode) and a.st_uid in (0,os.geteuid()) and 0<=a.st_size<=536870912,'unsupported public source file')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  require(len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(p.stat()),'public transport source changed')
 finally:os.close(fd)
 return b,{'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(a)}
def source_snapshot():
 rows={};total=0
 def walk(p,ancestry):
  nonlocal total
  require(time.monotonic()-BEGAN<=180,'tool transport metadata deadline')
  s=p.lstat();real=p.resolve(strict=True)
  require(real.is_relative_to(SOURCE),'public alias leaves prefix')
  t=real.stat();name=p.relative_to(SOURCE).as_posix()
  require(name not in rows and len(rows)<50000,'public source domain limit')
  row={'source_path':str(p),'resolved':str(real),'lstat':stamp(s),'target':stamp(t),'link':os.readlink(p) if stat.S_ISLNK(s.st_mode) else None}
  if stat.S_ISDIR(t.st_mode):
   ident=(t.st_dev,t.st_ino);require(ident not in ancestry,'public directory alias cycle')
   row['kind']='directory';rows[name]=row
   for child in sorted(p.iterdir(),key=lambda x:x.name):walk(child,(*ancestry,ident))
  else:
   raw,ref=transport_read(real);total+=len(raw)
   require(total<=2147483648,'public prefix byte bound')
   row.update(kind='file',reference=ref);rows[name]=row
 walk(SOURCE,())
 return rows
report={'schema':'hepta.audit.public-python-private-transport.v1','status':'STARTED','source':str(SOURCE),'destination':str(DEST),'project_executions':0,'source_mutations':0,'public_permissions_changed':False,'public_source_qualification_transferred':False,'metadata_whole_seconds':180,'closure':[]}
before=None
try:
 require(sys.version_info[:3]==(3,14,10),'public Python version differs')
 require(SOURCE==Path('/opt/hostedtoolcache/Python/3.14.10/x64'),'public Python source prefix differs')
 require(DEST.is_absolute() and not DEST.exists() and DEST.parent.resolve(strict=True)==DEST.parent,'destination must be fresh and canonical')
 before=source_snapshot()
 report['source_before']=save(META/'SOURCE_BEFORE.json',wire(before))
 DEST.mkdir(mode=0o700)
 copied={}
 for name,row in before.items():
  if name=='.':continue
  target=DEST/name
  if row['kind']=='directory':
   target.mkdir(mode=0o700,parents=True,exist_ok=True);continue
  raw,ref=transport_read(Path(row['resolved']))
  require(ref==row['reference'],'source changed between initial observation and copy')
  mode=0o755 if ref['native9']['st_mode']&0o111 else 0o644
  copied[name]=save(target,raw,mode)
 require(before==source_snapshot(),'complete public source domain changed after copy')
 executable=DEST/'bin/python3.14'
 require(str(executable) in {r['path'] for r in copied.values()},'private Python executable missing')
 clean={'HOME':os.environ['HOME'],'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':os.environ['TMPDIR'],'PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1'}
 probe="import sys,sysconfig,json,pathlib,math,ctypes,ssl,sqlite3,bz2,lzma,zlib; paths=sorted({line.split()[-1] for line in pathlib.Path('/proc/self/maps').read_text().splitlines() if line.split()[-1].startswith('/')}); print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'stdlib':sysconfig.get_path('stdlib'),'mapped_files':paths},sort_keys=True))"
 start=time.monotonic();result=subprocess.run([str(executable),'-I','-B','-c',probe],env=clean,capture_output=True,timeout=20,check=False)
 report['probe']={'argv':[str(executable),'-I','-B','-c',probe],'env':clean,'seconds':time.monotonic()-start,'returncode':result.returncode,'stdout':save(META/'PROBE.stdout',result.stdout),'stderr':save(META/'PROBE.stderr',result.stderr)}
 require(result.returncode==0,'private Python clean-environment probe failed')
 observed=json.loads(result.stdout);require(observed['version']==[3,14,10] and Path(observed['executable'])==executable and Path(observed['prefix'])==DEST and Path(observed['base_prefix'])==DEST and Path(observed['stdlib']).is_relative_to(DEST),'private Python relocation identity differs')
 loaded={}
 for name in observed['mapped_files']:
  p=Path(name).resolve(strict=True);loaded[str(p)]=ordinary(p)[1]
  require(not p.is_relative_to(SOURCE),'private Python loaded original public prefix')
 require(any('libpython3.14' in Path(p).name and Path(p).is_relative_to(DEST) for p in loaded),'private libpython not observed')
 for name,ref in copied.items():require(ordinary(DEST/name)[1]==ref,'private copied tool changed')
 require({p.relative_to(DEST).as_posix() for p in DEST.rglob('*') if p.is_file() or p.is_symlink()}==set(copied),'private file domain changed')
 after=source_snapshot();require(after==before,'complete public prefix changed')
 report['source_after']=save(META/'SOURCE_AFTER.json',wire(after))
 report['copied_files']=save(META/'PRIVATE_FILES.json',wire(copied))
 report['actual_loader_files']=loaded;report['executable']=copied['bin/python3.14'];report['file_count']=len(copied);report['bytes']=sum(x['bytes'] for x in copied.values())
 report['elapsed_seconds']=time.monotonic()-BEGAN;require(report['elapsed_seconds']<=180,'metadata publication deadline')
 report['status']='PASS_PRIVATE_PYTHON_TRANSPORT'
 save(META/'REPORT.json',wire(report))
 print(json.dumps({k:report[k] for k in ('status','file_count','bytes','elapsed_seconds','project_executions','source_mutations')},sort_keys=True))
except BaseException:
 report['status']='FAIL_PRIVATE_PYTHON_TRANSPORT';report['error']=traceback.format_exc()
 if before is not None:
  try:
   after=source_snapshot();report['source_failed_after']=save(META/'SOURCE_FAILED_AFTER.json',wire(after))
   if after!=before:report['closure'].append('public source changed')
  except BaseException as e:report['closure'].append(repr(e))
 if not (META/'REPORT.json').exists():save(META/'REPORT.json',wire(report))
 raise
