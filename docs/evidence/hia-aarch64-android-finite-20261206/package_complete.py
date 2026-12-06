"""Preserve complete original Android FAIL and corrected full-matrix evidence. Data only."""
from pathlib import Path
from hashlib import sha256
import io,json,os,stat,sys,tarfile,time
BEGAN=time.monotonic();DEADLINE=BEGAN+200
OUT=Path('/home/qq/hia-cfc999-android-native-finite-evidence-v2')
def require(ok,why):
    if not ok:raise ValueError(why)

def pin(b):return {'bytes':len(b),'sha256':sha256(b).hexdigest()}

def canonical(v):return(json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def signature(s):return[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def capture(p,cap=256<<20):
    require(time.monotonic()<DEADLINE,'200-second data budget expired')
    p=Path(p);require(p.is_absolute()and p.parent.resolve(strict=True)==p.parent,'indirect file')
    fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd);require(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and 0<=before.st_size<=cap,'unsafe file')
        parts=[];left=before.st_size
        while left:
            require(time.monotonic()<DEADLINE,'200-second data read expired')
            raw=os.read(fd,min(left,1<<20));require(bool(raw),'short file');parts.append(raw);left-=len(raw)
        require(not os.read(fd,1),'file grew')
        require(signature(before)==signature(os.fstat(fd))==signature(p.lstat()),'file changed')
        raw=b''.join(parts);return raw,{'path':str(p),**pin(raw),'descriptor':signature(before)}
    finally:os.close(fd)

def archive(path,files):
    manifest=canonical({n:pin(b)for n,b in sorted(files.items())})
    records=dict(files,**{'MEMBERS.json':manifest})
    with tarfile.open(path,'w:xz',preset=6)as t:
        for n,b in sorted(records.items()):
            require(time.monotonic()<DEADLINE,'archive budget expired')
            m=tarfile.TarInfo(n);m.size=len(b);m.mode=0o400;m.uid=m.gid=m.mtime=0;t.addfile(m,io.BytesIO(b))
    with tarfile.open(path,'r:xz')as t:actual={m.name:t.extractfile(m).read()for m in t}
    require(actual==records,'archive full readback differs')
    return {'path':str(path),**pin(path.read_bytes()),'members':len(records),'member_manifest':pin(manifest)}

os.umask(0o077);OUT.mkdir(mode=0o700)
receipts=sys.stdin.buffer.read((1<<20)+1);require(len(receipts)<=1<<20,'receipt input too large')
envelope=json.loads(receipts);require(envelope['scope'].startswith('Original process'),'wrong receipt domain')
files={'ORIGINAL-REQUESTS-AND-TERMINALS.json':receipts};frozen={}
for label,root,expected,passed in (
 ('original-failed-v1',Path('/home/qq/hia-cfc999-android-native-finite-v1'),{'bytes':111789,'sha256':'ba89c49f22ad893e90d60fc6e68350e12f211e77ebb72136bf0e060cfbc49221'},False),
 ('shell-v2-complete',Path('/home/qq/hia-cfc999-android-native-finite-v2'),{'bytes':152395,'sha256':'c4b5d9a9ee751bf53a83688697e9d0f768117deed00f4bc0a03bba5382f9ce19'},True)):
 raw,identity=capture(root/'REPORT.json');require(pin(raw)==expected,'original report changed')
 report=json.loads(raw);require(report['passed']is passed,'original outcome changed')
 if passed:
  require(len(report['results'])==34 and len(report['commands'])==46 and report['all_inputs_and_images_before_after_equal']is True and report['unknown_effect']is False,'incomplete full application')
 for p in sorted(root.rglob('*')):
  require(not p.is_symlink(),'source tree symlink')
  if p.is_dir():continue
  raw,descriptor=capture(p);files[label+'/'+p.relative_to(root).as_posix()]=raw;frozen[str(p)]=descriptor
 for path,descriptor in report['frozen_inputs'].items():
  require(capture(Path(path))[1]==descriptor,'original qualified input/tool changed')
  frozen[path]=descriptor
for label,p,expected in (
 ('construction/complete-caller-evidence.tar.xz',Path('/home/qq/hia-cfc999-android-native-finite-callers-complete-v1.tar.xz'),{'bytes':142092,'sha256':'abf2a4602e4ae545b4d9d13cd423c52aaac58c6c585237a32c8525f5df34b4d1'}),
 ('source/consumer-v1.py',Path('/home/qq/hia-cfc999-android-native-finite-consumer-v1.py'),{'bytes':16400,'sha256':'c1a2898508919880fc35e4abaa42a60bf16941dc02788950be6cdea341fbb67e'}),
 ('source/consumer-v2.py',Path('/home/qq/hia-cfc999-android-native-finite-consumer-v2.py'),{'bytes':16402,'sha256':'6df7917616630359e3b3976dbe0ea7effdf15be0be1801a7ccab4ae5b4cd3450'}),
 ('input/device-v1.tar.xz',Path('/home/qq/hia-cfc999-android-native-finite-device-input-v1.tar.xz'),{'bytes':115556,'sha256':'d883dc9f5292d8f9e5d69c11f5e343bc7934c722179a6956bd0ab4333e6ddbbd'}),
 ('input/device-v2.tar.xz',Path('/home/qq/hia-cfc999-android-native-finite-device-input-v2.tar.xz'),{'bytes':116056,'sha256':'001f9657e85cb99c1cfb91cac5942c6893bf61d143b93407625cfa425578d8bc'})):
 raw,descriptor=capture(p);require(pin(raw)==expected,'original named input differs');files[label]=raw;frozen[str(p)]=descriptor
raw,descriptor=capture(Path(__file__).resolve(strict=True));files['source/data-owner.py']=raw;frozen[descriptor['path']]=descriptor
require(len(files)<2000 and sum(len(b)for b in files.values())<64<<20,'unexpected evidence size')
result=archive(OUT/'complete-android-finite-evidence.tar.xz',files)
for path,descriptor in frozen.items():require(capture(Path(path))[1]==descriptor,'original evidence changed during packaging')
report={'schema':'hia.android.native-finite.complete-evidence.v2','scope':'DATA_ONLY','passed':True,'archive':result,'original_files_before_after_equal':True,'original_failed_v1_preserved':True,'no_target_reexecution':True,'elapsed_seconds_before_terminal_write':time.monotonic()-BEGAN}
with(OUT/'REPORT.json').open('xb')as f:f.write(canonical(report));f.flush();os.fsync(f.fileno())
print(json.dumps(report,sort_keys=True),flush=True)
require(time.monotonic()<DEADLINE,'data terminal exceeded original200 seconds')
