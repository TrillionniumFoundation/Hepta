"""Pack complete existing originals and split one exact data blob for Git transport."""
from pathlib import Path
import base64,gzip,hashlib,io,json,os,stat,tarfile
ROOT=Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001')
O=ROOT/'normal-author-001';D=ROOT/'publication-data';D.mkdir(exist_ok=False)
H='outputs/tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def take(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
 b=p.read_bytes();assert stamp(a)==stamp(p.lstat()) and len(b)==a.st_size;return b
def save(p,v):p.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
names=sorted(p.relative_to(O).as_posix() for p in O.rglob('*') if p.is_file());assert len(names)==20 and H in names
raws={name:take(O/name) for name in names};manifest=[{'path':name,**pin(raws[name]),'mode':stat.S_IMODE((O/name).lstat().st_mode)} for name in names]
save(D/'ORIGINAL_FILES.json',{'schema':'hepta.current-core-package-original-files.v1','source_input':'e9ea19974eaf98f2837f21970270e56ac69a416f','members':manifest,'files':20,'bytes':sum(x['bytes'] for x in manifest),'history_separately_retained':H})
archive=D/'NORMAL_ORIGINALS_EXCEPT_HISTORY.tar.gz'
with archive.open('wb') as target:
 with gzip.GzipFile(fileobj=target,mode='wb',filename='',mtime=0,compresslevel=9) as gz:
  with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tar:
   for name in names:
    if name==H:continue
    row=tarfile.TarInfo(name);row.size=len(raws[name]);row.mode=0o644;row.uid=row.gid=row.mtime=0;row.uname=row.gname=''
    tar.addfile(row,io.BytesIO(raws[name]))
with tarfile.open(archive,'r:gz') as tar:
 members=tar.getmembers();assert len(members)==19 and {x.name for x in members}==set(names)-{H}
 for item in members:
  assert item.isfile() and tar.extractfile(item).read()==raws[item.name]
history=raws[H];assert pin(history)=={'bytes':13538265,'sha256':'d61d0c90abfb30dcfabd651b5724cde5dff245a645d257ebd4c13c064f521fbd','git_blob':'d2eadc1e5007f3b3929e5e555892c97b48c480f2'}
text=base64.b64encode(history);parts=[]
for number,b in enumerate((text[:8388608],text[8388608:])):
 path='part-'+str(number).zfill(3)+'.b64';(D/path).write_bytes(b);parts.append({'path':path,**pin(b)})
assert b''.join((D/x['path']).read_bytes() for x in parts)==text and base64.b64decode(text,validate=True)==history
transport={'schema':'hepta.normal-package-history.transport.v1','source_input':'e9ea19974eaf98f2837f21970270e56ac69a416f','data_path':H.removeprefix('outputs/'),**pin(history),'parts':parts,'scope':'Exact original data publication only; no source or native execution.'}
save(D/'manifest.json',transport)
for name in names:assert take(O/name)==raws[name]
record={'schema':'hepta.current-core-package-original-transport-readback.v1','status':'PASS','files':20,'files_in_archive':19,'archive':pin(take(archive)),'history':pin(history),'parts':parts,'all_original_bytes_before_after_equal':True,'all_archive_member_bytes_equal':True,'product_or_control_reexecuted':False}
save(D/'TRANSPORT_READBACK.json',record)
(D/'NORMAL_ORIGINALS_EXCEPT_HISTORY.tar.gz.b64').write_bytes(base64.b64encode(take(archive)))
print(json.dumps(record))
