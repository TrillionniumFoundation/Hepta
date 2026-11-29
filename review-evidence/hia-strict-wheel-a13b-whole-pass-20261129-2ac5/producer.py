from pathlib import Path
import hashlib,json,os,stat,subprocess,sys,time
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5');N=W/'native-package-source'
D=N/'review-evidence/hia-strict-wheel-a13b-whole-pass-20261129-2ac5'
HEAD='a13bca2eff30da736937c710f2ddd4af27b54bc7'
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
readback=W/'a13b-whole-machine-originals-readback-v1'
assert json.loads((readback/'mac-readback.json').read_bytes())['status']=='FULL_MAC_INDEPENDENT_ORIGINALS_READBACK_PASS'
D.mkdir(mode=0o755);casdir=D/'cas';casdir.mkdir(mode=0o755)
paths={}
for p in sorted(readback.iterdir()):
 if p.is_file():paths['remote/'+p.name]=p
# The second, local copy of the nested tar is already fully preserved inside
# remote/originals.tar.gz and independently checked by this packet's reader.
for name in('a13b-whole-machine-complete-evidence-producer-v1.py','a13b-whole-machine-mac-readback-v1.py'):
 paths['observers/'+name]=W/name
pub=W/'a13b-normal-publication-v1'
for p in sorted(pub.rglob('*')):
 if p.is_file():paths['normal-publication/'+p.relative_to(pub).as_posix()]=p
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
manifest={'schema':'hepta.qa.a13b-complete-whole-and-machine-cas.v1','source_head':HEAD,'source_tree':'6f36f41be32def794d17b18930e1e1d7f102a019','files':rows,'cas':cas,'whole_status':'PASS','machine112_status':'FAIL','whole_native_delivery_qualified':False,'whole_worker_qualified':False,'public_facade_qualified':False,'legacy_retired':False}
mr=enc(manifest);(D/'manifest.json').write_bytes(mr);(D/'manifest.json').chmod(0o644)
template=(W/'a13b-whole-machine-packet-reader-template-v1.py').read_text()
assert template.count('@MANIFEST@')==1
reader=template.replace('@MANIFEST@',sha(mr));compile(reader,str(D/'verify_complete_originals.py'),'exec')
(D/'verify_complete_originals.py').write_text(reader);(D/'verify_complete_originals.py').chmod(0o644)
(D/'producer.py').write_bytes(Path(__file__).read_bytes());(D/'producer.py').chmod(0o644)
for name,path in paths.items():
 assert ident(path.lstat())==initial[name]and digest_file(path)==(rows[name]['bytes'],rows[name]['sha256']),name
result={'status':'COMPLETE_A13B_CAS_CAPTURE_PASS','source_head':HEAD,'packet':str(D),'logical_files':len(rows),'logical_bytes':sum(x['bytes']for x in rows.values()),'cas_objects':len(cas),'cas_bytes':sum(x['bytes']for x in cas.values()),'manifest_sha256':sha(mr),'reader_sha256':sha(reader.encode()),'seconds':time.monotonic()-start}
(W/'a13b-whole-machine-cas-producer-result.json').write_bytes(enc(result));print(json.dumps(result),flush=True)
argv=[sys.executable,'-I','-B',str(D/'verify_complete_originals.py'),'--packet',str(D),'--report',str(D/'portable-independent-readback.json')]
r=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
(W/'a13b-whole-machine-cas-readback.stdout').write_bytes(r.stdout);(W/'a13b-whole-machine-cas-readback.stderr').write_bytes(r.stderr)
print(r.stdout.decode(),flush=True);print(r.stderr.decode(),flush=True);r.check_returncode()
