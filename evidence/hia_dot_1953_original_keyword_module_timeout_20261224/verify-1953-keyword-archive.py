import tarfile,hashlib,os,stat,json
from pathlib import Path
base=Path('/tmp/hia24d-current');archive=Path('hia-1702-cold-raw/1953-keyword-complete.tar.gz')
def stream_sha(f):
 h=hashlib.sha256()
 while chunk:=f.read(1<<20):h.update(chunk)
 return h.hexdigest()
def file_sha(p):
 with p.open('rb') as f:return stream_sha(f)
expected={}
for top in ['1953-keyword.json','1953-keyword.evidence']:
 p=base/top
 for x in [p]+(list(p.rglob('*')) if p.is_dir() else []):
  expected[str(x.relative_to(base))]=x
seen=set();count=0;bytes_regular=0
with tarfile.open(archive,'r|gz') as t:
 for member in t:
  name=member.name.rstrip('/');assert name in expected and name not in seen,name;seen.add(name);p=expected[name];s=p.lstat();assert (member.mode&0o7777)==stat.S_IMODE(s.st_mode),(name,oct(member.mode),oct(s.st_mode))
  if member.isdir():assert p.is_dir() and not p.is_symlink()
  elif member.issym():assert p.is_symlink() and os.readlink(p)==member.linkname
  elif member.islnk():
   target=expected[member.linkname];assert p.is_file() and not p.is_symlink() and p.stat().st_ino==target.stat().st_ino
  elif member.isfile():
   assert stat.S_ISREG(s.st_mode) and member.size==s.st_size
   assert stream_sha(t.extractfile(member))==file_sha(p),name
   count+=1;bytes_regular+=member.size
  else:raise ValueError(name)
assert seen==set(expected),(len(seen),len(expected))
r={'schema':'hepta.hia.dot.cold-raw-archive-lossless-readback.v1','archive_name':archive.name,'archive_sha256':file_sha(archive),'archive_bytes':archive.stat().st_size,'all_directory_file_link_members':len(seen),'regular_files_rehashed':count,'regular_bytes_rehashed':bytes_regular,'all_exact':True}
Path('/tmp/hia-wave9-convergence/provenance/1953-keyword-raw-archive-readback.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(r)
