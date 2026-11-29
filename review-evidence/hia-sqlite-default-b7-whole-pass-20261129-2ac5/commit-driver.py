from pathlib import Path
from hashlib import sha256
import json,os,stat,subprocess,sys,time
W=Path('/Users/qianqi/work/hia-sqlite-original-831110-20261129-2ac5')
S=W/'current-source';D=S/'review-evidence/hia-sqlite-default-b7-whole-pass-20261129-2ac5'
O=W/'sqlite-default-b7-proof-commit-v1';O.mkdir(mode=0o700)
HEAD='b7aba0522f926f34d1e1699c136a857c09c2cdbd'
def enc(x):return(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}
calls=[]
def git(*args,timeout=300):
 at=time.monotonic();r=subprocess.run(['/usr/bin/git','-C',str(S),*args],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
 n=len(calls);(O/(str(n)+'.stdout')).write_bytes(r.stdout);(O/(str(n)+'.stderr')).write_bytes(r.stderr)
 calls.append({'args':args,'returncode':r.returncode,'seconds':time.monotonic()-at})
 assert r.returncode==0,(args,r.stderr.decode(errors='replace'))
 return r.stdout
assert git('rev-parse','HEAD').decode().strip()==HEAD
assert git('diff','--name-only')==b'' and git('diff','--cached','--name-only')==b''
assert git('branch','--show-current').decode().strip()=='codex/hia-sqlite-default-package-20261129-2ac5'
mraw=(D/'manifest.json').read_bytes();manifest=json.loads(mraw)
assert sha256(mraw).hexdigest()=='983c5081ad33a89349232ef680186e12c94978ea4e312dee8f550984e71e29e8'
assert manifest['source_head']==HEAD and manifest['whole_status']=='PASS' and manifest['captured_source_sqlite_default_status']=='PASS'
proof=json.loads((D/'portable-independent-readback.json').read_bytes())
assert proof['status']=='COMPLETE_SQLITE_DEFAULT_WHOLE_ORIGINALS_READBACK_PASS'
assert proof['manifest_sha256']==sha256(mraw).hexdigest() and proof['cas_objects']==35
assert proof['cas_bytes']==854742981
for name in ('sqlite-default-b7-cas-producer-result.json','sqlite-default-b7-cas-readback.stdout','sqlite-default-b7-cas-readback.stderr'):
 raw=(W/name).read_bytes()
 with (D/name).open('xb') as f:f.write(raw)
(D/'commit-driver.py').write_bytes(Path(__file__).read_bytes())
relative=D.relative_to(S).as_posix()
files=[]
for p in sorted(D.rglob('*')):
 if p.is_dir():continue
 info=p.lstat();assert stat.S_ISREG(info.st_mode) and info.st_nlink==1,str(p)
 p.chmod(0o644);files.append(p.relative_to(S).as_posix())
git('add','--',relative)
changed=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
assert set(changed)==set(files)
assert all(name.startswith(relative+'/') for name in changed)
git('diff','--cached','--check')
git('commit','-m','Qualify matching native wheel and ordinary SQLite defaults',timeout=600)
head=git('rev-parse','HEAD').decode().strip();tree=git('rev-parse','HEAD^{tree}').decode().strip()
assert git('rev-parse','HEAD^').decode().strip()==HEAD
assert git('status','--porcelain=v1','--untracked-files=no')==b''
result={'status':'NORMAL_EVIDENCE_CHILD_COMMIT_PASS','head':head,'tree':tree,'parent':HEAD,'qualified_source_head':HEAD,
        'branch':'codex/hia-sqlite-default-package-20261129-2ac5','paths':changed,'path_count':len(changed),
        'manifest_sha256':sha256(mraw).hexdigest(),'cas_objects':35,'cas_bytes':854742981,
        'whole_worker_qualified':False,'public_facade_qualified':False,'legacy_retired':False,'calls':calls}
(O/'result.json').write_bytes(enc(result))
print(json.dumps({k:v for k,v in result.items() if k not in ('calls','paths')},sort_keys=True),flush=True)
