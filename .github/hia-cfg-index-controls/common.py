import hashlib,json,os,stat,time
from pathlib import Path
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def require(v,m):
 if not v:raise ValueError(m)
def stamp(s):return {k:getattr(s,k) for k in FIELDS}
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def read(p):
 p=Path(p);require(p.is_absolute() and p.resolve(strict=True)==p,'canonical file required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);require(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid in (0,os.geteuid()) and not a.st_mode&0o022,'ordinary file required: '+str(p))
  require(0<=a.st_size<=536870912,'file capacity')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  require(len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(p.lstat()) and p.resolve(strict=True)==p,'file changed')
 finally:os.close(fd)
 return b,{'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(a)}
def put(p,b,mode=0o600):
 p=Path(p);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 raw,r=read(p);require(raw==b,'complete output readback');return r
def snapshot(root,skip_git=False):
 result={}
 for p in sorted(Path(root).rglob('*')):
  name=p.relative_to(root)
  if skip_git and '.git' in name.parts:continue
  if p.is_file() or p.is_symlink():result[name.as_posix()]=read(p)[1]
 return result
def admitted(ref):
 raw,actual=read(Path(ref['path']));require(actual==ref,'reference differs: '+ref['path']);return raw
def load_module(name,path):
 import importlib.util,sys
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
 sys.modules[name]=module;spec.loader.exec_module(module);return module
