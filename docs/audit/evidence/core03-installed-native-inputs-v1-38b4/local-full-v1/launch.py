"""Launch one frozen full installed-input gate after exact local admission."""
import hashlib,json,os,stat,sys
from pathlib import Path
request=json.loads(sys.stdin.read())
root=Path("/home/qq/hia-audit-38b4-20261213/core03-owned-inputs-full-local-v1")
assert request["root"]==str(root) and request["min_free_bytes"]==4*1024**3
assert len(request["files"])==5
def version(s):
 return ":".join(map(str,(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)))
def check(row):
 path=Path(row["path"])
 assert path.is_absolute()
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  before=os.fstat(fd)
  assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid()
  assert stat.S_IMODE(before.st_mode)==row["mode"] and version(before)==row["version"]
  digest=hashlib.sha256();count=0
  while block:=os.read(fd,1048576):
   count+=len(block);assert count<=row["bytes"];digest.update(block)
  assert count==row["bytes"] and digest.hexdigest()==row["sha256"]
  assert version(os.fstat(fd))==row["version"]==version(os.stat(path,follow_symlinks=False))
  return dict(path=str(path),bytes=count,sha256=digest.hexdigest(),version=row["version"],mode=row["mode"])
 finally:
  os.close(fd)
source=root/"source";assert source.is_dir()
for row in request["files"]:
 assert Path(row["path"]).is_relative_to(source)
checked=[check(row) for row in request["files"]]
capsule=check(request["capsule"])
output=root/"output"
try:
 os.lstat(output)
except FileNotFoundError:
 pass
else:
 raise RuntimeError("unique full gate output already exists")
v=os.statvfs(root);free=v.f_bavail*v.f_frsize
assert free>=request["min_free_bytes"],"four-GiB full gate admission"
report=dict(schema="hepta.audit.installed-full-local-admission.v1",passed=True,
 source_commit=request["source_commit"],files=checked,capsule=capsule,
 free_before=free,minimum_free_bytes=request["min_free_bytes"],
 public_capsule_parts_verified_at_launch=False,published_parts_at_launch=31,
 source_head="81635e24f56c18120f7430bece161452324a6718",source_count=1889,
 current_1913_qualification_granted=False,production_activated=False,
 native_qualification_seconds=1830,native_cleanup_seconds=3,
 outer_stage_limits_seconds=[600,180,1920],full_gate_result_pending=True)
raw=(json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode()
fd=os.open(root/"PRELAUNCH.json",os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as f:
 f.write(raw);f.flush();os.fchmod(f.fileno(),0o400);os.fsync(f.fileno())
print(json.dumps(dict(preflight_passed=True,free_before=free,full_gate_result_pending=True)),flush=True)
os.execv("/usr/bin/python3",["/usr/bin/python3","-I","-S","-B",
 str(source/".github/scripts/qualify_hia_installed_native_inputs.py"),
 "--retained-capsule",request["capsule"]["path"],"--output",str(output)])
