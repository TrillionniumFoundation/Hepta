import hashlib,json,os,stat,sys
from pathlib import Path
root=Path(sys.argv[1]);code=int(sys.argv[2])
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def save(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==b
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
record={'schema':'hepta.audit.module-aarch64-github-host-exit.v1','returncode':code,'external_wallclock_seconds':570,'external_cleanup_seconds':3,'scope':'component-only; no cold/release/physical-arm qualification','final_pair':None}
path=root/'component/REPORT.json'
if path.exists():
 raw=path.read_bytes();report=json.loads(raw)
 record['component_report']={'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 record['component_status']=report['status'];record['closure']=report['closure']
 record['passed']=code==0 and report['status']=='PASS_MODULE_AARCH64_DESKTOP_COMPONENT' and not report['closure']
 for name in report.get('generated_changed',[]):
  p=root/'Core'/name
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
  try:
   first=os.fstat(fd);assert stat.S_ISREG(first.st_mode) and first.st_nlink==1
   with os.fdopen(fd,'rb',closefd=False) as f:b=f.read()
   last=os.fstat(fd);fields=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
   assert all(getattr(first,k)==getattr(last,k)==getattr(p.stat(),k) for k in fields)
  finally:os.close(fd)
  expected=report['generated_relations'][name]['after']
  assert len(b)==expected['bytes'] and hashlib.sha256(b).hexdigest()==expected['sha256']
  save(root/'generated'/name,b)
else:record['passed']=False;record['component_status']='REPORT_MISSING'
save(root/'HOST_EXIT.json',wire(record))
print(json.dumps(record,sort_keys=True))
sys.exit(0 if record['passed'] else 1)
