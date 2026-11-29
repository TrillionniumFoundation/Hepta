
from pathlib import Path
import hashlib,json,os,stat,subprocess,sys,time
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5');N=W/'native-package-source'
D=N/'review-evidence/hia-machine112-original-abort-observer-20261129-2ac5'
HEAD='9be15c3c3bc59d8a91195503d6e1127cfead0a1b'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def ident(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def digest_file(p):
 h=hashlib.sha256();size=0
 with p.open('rb')as f:
  while raw:=f.read(1<<20):h.update(raw);size+=len(raw)
 return size,h.hexdigest()
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
assert subprocess.check_output(['git','-C',str(N),'rev-parse','HEAD'],env=env).decode().strip()==HEAD
assert not subprocess.check_output(['git','-C',str(N),'status','--porcelain=v1','--untracked-files=no'],env=env).strip()
readback=W/'machine112-9be15-mac-readback-v1'
assert json.loads((readback/'mac-readback.json').read_bytes())['status']=='FULL_MAC_INDEPENDENT_ORIGINALS_READBACK_PASS'
D.mkdir(mode=0o755);casdir=D/'cas';casdir.mkdir(mode=0o755)
paths={}
for prefix,root in[('remote',readback),('preparation-originals',W/'machine112-9be-preparation-originals-v1')]:
 for p in sorted(root.rglob('*')):
  if p.is_file():paths[prefix+'/'+p.relative_to(root).as_posix()]=p
for name in('manifest.json','result.json','mac-readback.json'):
 paths['prior-local/'+name]=W/'machine112-qa4fa248-failure-mac-readback-v1'/name
for name in('machine112-9be15-complete-evidence-producer-v1.py','machine112-9be15-mac-readback-v1.py'):
 paths['observers/'+name]=W/name
paths['observers/cas-producer.py']=Path(__file__)
rows={};cas={};initial={};start=time.monotonic()
for name,path in sorted(paths.items()):
 s=path.lstat();assert stat.S_ISREG(s.st_mode)and s.st_nlink==1
 initial[name]=ident(s);parts=[];h=hashlib.sha256();size=0
 with path.open('rb')as f:
  while raw:=f.read(64<<20):
   key=sha(raw);target=casdir/key
   if key not in cas:
    with target.open('xb')as out:out.write(raw)
    target.chmod(0o644);cas[key]={'bytes':len(raw),'sha256':key,'stored_mode':0o644}
   else:assert target.read_bytes()==raw
   parts.append({'bytes':len(raw),'sha256':key});h.update(raw);size+=len(raw)
 assert size==s.st_size and ident(path.lstat())==initial[name]
 rows[name]={'original_path':str(path),'bytes':size,'sha256':h.hexdigest(),'original_mode':stat.S_IMODE(s.st_mode),'physical_identity':list(initial[name]),'parts':parts}
m={'schema':'hepta.qa.original-machine112-complete-cas.v1','qa_source_head':HEAD,'qa_source_tree':'3802887236f08d85dd916bb7c49bfba6dd6ef7f2','product_cold_source_head':'a13bca2eff30da736937c710f2ddd4af27b54bc7','files':rows,'cas':cas,'machine112_status':'PASS','previous_machine112_status':'FAIL_TIMEOUT','whole_native_delivery_qualified':False,'whole_worker_qualified':False,'public_facade_qualified':False,'legacy_retired':False}
mr=enc(m);(D/'manifest.json').write_bytes(mr);(D/'manifest.json').chmod(0o644)
template=(W/'machine112-9be15-packet-reader-template-v1.py').read_text();assert template.count('@MANIFEST@')==1
reader=template.replace('@MANIFEST@',sha(mr));compile(reader,str(D/'verify_complete_originals.py'),'exec')
(D/'verify_complete_originals.py').write_text(reader);(D/'verify_complete_originals.py').chmod(0o644)
(D/'producer.py').write_bytes(Path(__file__).read_bytes());(D/'producer.py').chmod(0o644)
for name,path in paths.items():assert ident(path.lstat())==initial[name]and digest_file(path)==(rows[name]['bytes'],rows[name]['sha256']),name
r={'status':'COMPLETE_MACHINE112_CAS_CAPTURE_PASS','source_head':HEAD,'packet':str(D),'logical_files':len(rows),'logical_bytes':sum(v['bytes']for v in rows.values()),'cas_objects':len(cas),'cas_bytes':sum(v['bytes']for v in cas.values()),'manifest_sha256':sha(mr),'reader_sha256':sha(reader.encode()),'seconds':time.monotonic()-start}
(W/'machine112-9be15-cas-producer-result.json').write_bytes(enc(r));print(json.dumps(r),flush=True)
p=subprocess.run([sys.executable,'-I','-B',str(D/'verify_complete_originals.py'),'--packet',str(D),'--report',str(D/'portable-independent-readback.json')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
(W/'machine112-9be15-cas-reader.stdout').write_bytes(p.stdout);(W/'machine112-9be15-cas-reader.stderr').write_bytes(p.stderr)
print(p.stdout.decode(),flush=True);print(p.stderr.decode(),flush=True);p.check_returncode()
