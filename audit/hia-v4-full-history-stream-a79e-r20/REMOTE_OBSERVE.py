import base64,hashlib,json,os,re,stat,sys,time
from pathlib import Path
START=time.monotonic_ns();DEADLINE=START+30_000_000_000
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def need(v,m):
 if not v:raise ValueError(m)
def tick():need(time.monotonic_ns()<DEADLINE,'original metadata deadline')
def wire(v):return (json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def oid(t,b):return hashlib.sha1(t.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def native(s):return {k:getattr(s,k) for k in FIELDS}
def canonical(p):
 need(p.is_absolute() and p.resolve(strict=True)==p and all(x not in ('','.','..') for x in str(p).split('/')[1:]),'ordinary existing absolute path: '+str(p))
def regular(p,single=False,contents=False):
 tick();s=p.lstat();need(stat.S_ISREG(s.st_mode) and not s.st_mode&0o7022 and s.st_uid in (0,os.geteuid()),'ordinary readable input: '+str(p))
 if single:need(s.st_nlink==1,'new target must be single-link: '+str(p))
 need(0<=s.st_size<=2<<30,'bounded complete input')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC);parts=[];sha=hashlib.sha256();blob=hashlib.sha1(b'blob '+str(s.st_size).encode()+b'\0');n=0
 try:
  need(native(os.fstat(fd))==native(s),'opened physical identity')
  while n<s.st_size:
   tick();b=os.read(fd,min(1<<20,s.st_size-n));need(b,'unexpected truncated file');n+=len(b);sha.update(b);blob.update(b)
   if contents:parts.append(b)
  need(not os.read(fd,1) and native(os.fstat(fd))==native(p.lstat())==native(s),'complete read/native9 identity')
 finally:os.close(fd)
 row={'kind':'file','path':str(p),'bytes':n,'sha256':sha.hexdigest(),'git_blob':blob.hexdigest(),'native9':native(s)}
 return (row,b''.join(parts)) if contents else row
def snapshot(p,skip_git=False,single=False):
 out=[]
 def visit(q):
  tick();need(len(out)<50000,'domain record bound');s=q.lstat()
  if stat.S_ISDIR(s.st_mode):
   need(s.st_uid in (0,os.geteuid()) and not s.st_mode&0o7022,'ordinary input directory')
   out.append({'kind':'directory','path':str(q),'native9':native(s)})
   for c in sorted(q.iterdir(),key=lambda z:z.name):
    if skip_git and c==p/'.git':continue
    visit(c)
  elif stat.S_ISLNK(s.st_mode):
   target=os.readlink(q);resolved=q.resolve(strict=True)
   target_record=regular(resolved) if resolved.is_file() else {'kind':'directory','native9':native(resolved.stat())}
   out.append({'kind':'symlink','path':str(q),'native9':native(s),'target':target,'resolved':str(resolved),'target_identity':target_record})
   need(os.readlink(q)==target and native(q.lstat())==native(s),'input alias changed')
  else:out.append(regular(q,single=single))
 visit(p);return out

EXPECTED = {'Carrier.commit.raw': {'bytes': 784, 'sha256': '71bfcdb16c86a5df284911f8c092bc82357a0b157449f6b5e80c389a72595d54'}, 'Carrier.objects.txt': {'bytes': 403730, 'sha256': 'f927196b8e04d726cc0e687d1cde1ab2157ad29b3bfa509510bfd437311c40ed'}, 'Carrier.pack': {'bytes': 75149363, 'sha256': 'c67f298afe0744f9d23c6f8c1bf7197dc915852e399b3ef2bf0e457ed7473550'}, 'Carrier.rows.json': {'bytes': 1880819, 'sha256': '05c5841eb53020cad6acbda41603119f665a71e9915bcdaef442f89113d4c119'}, 'Carrier.shallow': {'bytes': 82, 'sha256': '9991cfa46ff46c65bb2204153ba67db9517f9c52b8d9107f6eb12c151c8f62b8'}, 'Core.commit.raw': {'bytes': 958, 'sha256': '2d29e83cadb490c02e121e7a4c74a1211ab48425b913147e92b33c77d67fafc3'}, 'Core.objects.txt': {'bytes': 390467, 'sha256': '498ec02d67ad1b2780f5b3a4fdd6b2e86a3a484b996563c6239eeacbfdaecdbd'}, 'Core.pack': {'bytes': 74766965, 'sha256': '032fb1805b6e0a53ac2d5467c83781bc028a3ff48b2e90c07242f750a94f25a5'}, 'Core.rows.json': {'bytes': 1631502, 'sha256': 'b8d509797c0e695f31b22f3625ca3c95130ea094e1b23bcb247b21c456992830'}, 'Core.shallow': {'bytes': 41, 'sha256': 'dc5bd1f0a94d0a1c9e494fcdb14a7bf3a4dffc8a0bf8cd486fda1ebe6c65a961'}, 'Runtime.commit.raw': {'bytes': 766, 'sha256': '4b681bb5d2445b8a0f802bde95c2d7c8fd2c7912b630ac58ef4b3bffdcd5caf2'}, 'Runtime.objects.txt': {'bytes': 2158533, 'sha256': 'b052db227a5b5b3f38b6ea27c49a6143155af36b9467fef29514a1a186361337'}, 'Runtime.pack': {'bytes': 1242193091, 'sha256': 'b0bfeaf62d84370bcc0e0b27cc445e73d2a5aa40e22231c4cd9a5598b0b9a5be'}, 'Runtime.rows.json': {'bytes': 3458431, 'sha256': '9aabf815b51a1eaf006810425794835e70ff572375603be0ac17ae77799d2dc8'}, 'Runtime.shallow': {'bytes': 0, 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}, 'EXPORT.json': {'bytes': 6713, 'sha256': '294a19b8e465a67df9538a0a00ae83daeec4d8d18296b47e4b9a782157ddc576'}, 'REPORT.json': {'bytes': 166873, 'sha256': 'e584fdcecc7972345dfe5496837703fec045a4ec27eb2814e7e0b007836bc7c7'}, 'FINAL.json': {'bytes': 445, 'sha256': '00a276c9673b2de67e9584d04e059a2a18b277aba21010df294ff642822194c8'}}
ALLOWED_NAMES = frozenset(EXPECTED)
PYTHON_PREFIX = Path('/home/alex/HeptaRuntimeTasks/hia-python31410-official-private-transport-a79e-r1/python')
INBOX = Path('/home/alex/HeptaRuntimeTasks/hia-final-c7-r4-v4-incoming-a79e-r1/incoming')
INBOX_REPORT = INBOX.parent/'metadata/REPORT.json'
INBOX_REPORT_PIN = {'bytes':29898,'sha256':'e5c5a02780114b92716fae54cd811cc4bca8c22f03c3402e367aebd85779b67a'}

RECEIVER_REF = {'path': '/home/alex/HeptaRuntimeTasks/hia-v4-receive-09085967e3ea43b3.py', 'bytes': 12320, 'sha256': '09085967e3ea43b38057e3f0c1ed122919263ab613e3777d07b90106af1078d5'}
canonical(PYTHON_PREFIX);canonical(INBOX)
need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,14,10)
     and Path(sys.prefix)==Path(sys.base_prefix)==PYTHON_PREFIX,'actual strict private receiver interpreter')
info=INBOX.lstat();need(stat.S_ISDIR(info.st_mode) and info.st_uid==os.geteuid() and stat.S_IMODE(info.st_mode)==0o700,'actual admitted private inbox')
domains={}
domains['PYTHON_PREFIX']=snapshot(PYTHON_PREFIX,single=True)
domains['ENV_TOOL']=snapshot(Path('/usr/bin/env'))
domains['RECEIVER']=snapshot(Path(RECEIVER_REF['path']),single=True)
need({k:domains['RECEIVER'][0][k] for k in ('bytes','sha256')}=={k:RECEIVER_REF[k] for k in ('bytes','sha256')},'complete receiver source pin')
domains['INBOX_REPORT']=snapshot(INBOX_REPORT,single=True)
need({k:domains['INBOX_REPORT'][0][k] for k in ('bytes','sha256')}==INBOX_REPORT_PIN,'complete actual inbox report pin')
original=json.loads(INBOX_REPORT.read_bytes())
need(original['status']=='PASS_METADATA_ONLY' and original['phase']=='inbox' and original['closure']==[] and original['create_only_inbox']==str(INBOX),'original successful inbox relationship')
maps=Path('/proc/self/maps').read_bytes()
paths=sorted({line.split(None,5)[5].decode().strip() for line in maps.splitlines() if len(line.split(None,5))==6 and line.split(None,5)[5].startswith(b'/')})
for i,path in enumerate(paths):domains['LOADED_%03d'%i]=snapshot(Path(path).resolve(strict=True))
files={};names=sorted(x.name for x in INBOX.iterdir())
need(set(names)<=set(EXPECTED),'only closed published filenames, no partial stage')
for name in names:
    row=regular(INBOX/name,single=True)
    need({k:row[k] for k in ('bytes','sha256')}==EXPECTED[name],'full actual received file pin')
    files[name]=row
disk=os.statvfs(INBOX);tick()
result={'schema':'hepta.audit.v4-pinned-ssh-inbox-snapshot.v1','status':'PASS_METADATA_ONLY','product_executions':0,
        'started_ns':START,'deadline_ns':DEADLINE,'domains':domains,'files':files,'inbox_native9':native(info),
        'available_bytes':disk.f_bavail*disk.f_frsize,'python_mapping_paths':paths,'finished_ns':time.monotonic_ns()}
print(wire(result).decode(),end='',flush=True)
raise SystemExit(0 if time.monotonic_ns()<DEADLINE else 1)
