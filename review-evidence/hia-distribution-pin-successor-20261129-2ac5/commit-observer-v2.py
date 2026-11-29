from pathlib import Path
import hashlib,json,os,shutil,stat,subprocess,time,traceback
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5');N=W/'native-package-source';Q=W/'machine112-pin-successor-source-controls-v1'
P=N/'review-evidence/hia-distribution-pin-successor-20261129-2ac5';O=W/'machine112-pin-successor-commit-v2'
O.mkdir(mode=0o700);start=time.monotonic();parent='d0e14a6ffa728d327ff21b8199cc438d98860c48'
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(N),*a],env=env)
def save(n,v):(O/n).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
result={'status':'STARTED','parent':parent,'v1_failure_retained':True}
try:
 assert git('rev-parse','HEAD').decode().strip()==parent
 old=W/'machine112-pin-successor-commit-v1'
 failed=json.loads((old/'result.json').read_bytes());assert failed['status']=='FAIL'
 rawdiff=(old/'diff-check.stdout').read_bytes()
 assert hashlib.sha256(rawdiff).hexdigest()=='31ea2df9b9a53708be691c93e1dd0ab64c6d9ea1a42235eaec2a8f41665cee7f'
 assert (P/'source-changes.diff').read_bytes()==(Q/'source-changes.diff').read_bytes()
 q=json.loads((Q/'result.json').read_bytes());assert q['status']=='PASS'and q['returncode']==0
 changes=q['source_changes'];assert len(changes)==5
 for name,row in changes.items():
  raw=(N/name).read_bytes();assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']
 for name,pin in q['original_method_and_product_pins'].items():assert hashlib.sha256((N/name).read_bytes()).hexdigest()==pin
 shutil.copytree(old,P/'commit-observer-v1')
 (P/'commit-observer-v1/driver.py').write_bytes((W/'machine112-pin-successor-commit-v1.py').read_bytes())
 (P/'commit-observer-v2.py').write_bytes(Path(__file__).read_bytes())
 note='\nThe first commit observer stopped before commit because a complete captured diff contains literal context-space lines. That original failure and the unmodified diff remain here. The successor checks whitespace in all five source changes, this README, and executable evidence drivers; immutable raw evidence is checked byte for byte, without normalizing its contents.\n'
 with(P/'README.md').open('a')as f:f.write(note)
 expected=set(changes)
 for p in P.rglob('*'):
  s=p.lstat()
  if p.is_dir():p.chmod(0o755)
  else:
   assert stat.S_ISREG(s.st_mode)and s.st_nlink==1;p.chmod(0o644);expected.add(p.relative_to(N).as_posix())
 git('add','--sparse','--',*sorted(changes),P.relative_to(N).as_posix())
 actual=set(git('diff','--cached','--name-only','-z').decode().split('\0'))-{''}
 assert actual==expected
 checked=sorted(set(changes)|{p for p in expected if p.endswith('.py')or p.endswith('/README.md')})
 r=subprocess.run(['git','-C',str(N),'diff','--cached','--check','--',*checked],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 (O/'diff-check.stdout').write_bytes(r.stdout);(O/'diff-check.stderr').write_bytes(r.stderr);assert r.returncode==0
 save('whitespace-source-scope.json',checked)
 rows={}
 for name in sorted(expected):
  p=N/name;raw=p.read_bytes()
  blob=git('hash-object','--no-filters',str(p)).decode().strip()
  assert git('rev-parse',':'+name).decode().strip()==blob
  rows[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'blob':blob}
 save('physical-and-index.json',rows)
 r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(N),'commit','-m','Validate existing canonical and Core JSON wheel pin fields in distribution QA'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
 (O/'commit.stdout').write_bytes(r.stdout);(O/'commit.stderr').write_bytes(r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
 head=git('rev-parse','HEAD').decode().strip();tree=git('rev-parse','HEAD^{tree}').decode().strip()
 assert git('rev-parse','HEAD^').decode().strip()==parent
 assert not git('status','--porcelain=v1','--untracked-files=no').strip()
 assert not git('diff','a13bca2eff30da736937c710f2ddd4af27b54bc7',head,'--','hepta','examples','native','docs','setup.py').strip()
 result.update(status='NORMAL_QA_SUCCESSOR_COMMITTED',head=head,tree=tree,paths=len(expected),source_changes=changes,product_bytes_unchanged=True,original_methods_unchanged=True,new_source_methods=11)
except BaseException:result.update(status='FAIL',exception=traceback.format_exc())
finally:
 result['seconds']=time.monotonic()-start;save('result.json',result);print(json.dumps(result),flush=True)
raise SystemExit(0 if result['status']=='NORMAL_QA_SUCCESSOR_COMMITTED'else 1)
