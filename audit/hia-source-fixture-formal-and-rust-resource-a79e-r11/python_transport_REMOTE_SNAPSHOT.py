import os,sys,json,hashlib,stat,time
from pathlib import Path
DEADLINE=time.monotonic()+60
FIELDS=("st_dev","st_ino","st_uid","st_gid","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def need(x,message):
 if not x:raise RuntimeError(message)
def native(st):return {k:getattr(st,k) for k in FIELDS}
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def wire(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def capture(path):
 path=Path(path);old=path.lstat();need(stat.S_ISREG(old.st_mode) and old.st_nlink==1,"ordinary single-link input: "+str(path))
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  opened=os.fstat(fd);need(native(opened)==native(old),"input changed on open")
  h=hashlib.sha256();n=0
  while True:
   need(time.monotonic()<DEADLINE,"original transport deadline")
   b=os.read(fd,1048576)
   if not b:break
   n+=len(b);h.update(b)
  need(native(os.fstat(fd))==native(old)==native(path.lstat()),"input changed during read")
 finally:os.close(fd)
 need(n==old.st_size,"full input byte count")
 return {"path":str(path),"bytes":n,"sha256":h.hexdigest(),"native9":native(old)}
def snapshot(root):
 root=Path(root);need(root.resolve(strict=True)==root and root.is_dir(),"canonical prefix required")
 files={};dirs={".":native(root.lstat())}
 for parent,dnames,fnames in os.walk(root,followlinks=False):
  dnames.sort();fnames.sort()
  for name in dnames:
   p=Path(parent)/name;st=p.lstat();need(stat.S_ISDIR(st.st_mode),"prefix directory alias refused")
   dirs[p.relative_to(root).as_posix()]=native(st)
  for name in fnames:
   p=Path(parent)/name;files[p.relative_to(root).as_posix()]=capture(p)
 need(len(files)==10072 and sum(r["bytes"] for r in files.values())==468492032,"complete original Python inventory differs")
 return {"files":files,"directories":dirs}

prefix=Path("/home/alex/HeptaRuntimeTasks/hia-fixed15-python-command-a79e-r1/python")
reference=Path("/home/alex/HeptaRuntimeTasks/hia-fixed15-python-command-a79e-r1/metadata/PRIVATE_AFTER.json")
report=Path("/home/alex/HeptaRuntimeTasks/hia-fixed15-python-command-a79e-r1/metadata/REPORT.json")
a=capture(reference);need(a["bytes"]==5990133 and a["sha256"]=="778cfce4c72d1944c82a57839cd3bed77f0d882c7dffd85145220ad487ba69a7","original prefix manifest differs")
b=capture(report);need(b["bytes"]==18483 and b["sha256"]=="f48e9d1a7aace1325dfb64f570980d90383088e9b578d97b52e896a38a70e848","original prefix report differs")
observed=snapshot(prefix);need(observed["files"]==json.loads(reference.read_bytes()),"current donor is not the complete original private prefix")
need(capture(reference)==a and capture(report)==b,"original dependency evidence moved")
observed.update(reference=a,original_report=b)
sys.stdout.buffer.write(wire(observed));sys.stdout.buffer.flush()
need(time.monotonic()<DEADLINE,"remote metadata publication exceeded finite deadline")
