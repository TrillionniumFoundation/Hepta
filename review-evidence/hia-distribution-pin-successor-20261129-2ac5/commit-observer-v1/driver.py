from pathlib import Path
import hashlib,json,os,shutil,stat,subprocess,time,traceback
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5');N=W/'native-package-source';Q=W/'machine112-pin-successor-source-controls-v1'
P=N/'review-evidence/hia-distribution-pin-successor-20261129-2ac5';O=W/'machine112-pin-successor-commit-v1'
O.mkdir(mode=0o700);start=time.monotonic();parent='d0e14a6ffa728d327ff21b8199cc438d98860c48'
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(N),*a],env=env)
def save(n,v):(O/n).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
result={'status':'STARTED','parent':parent}
try:
 assert git('rev-parse','HEAD').decode().strip()==parent and not git('diff','--cached','--name-only').strip()
 q=json.loads((Q/'result.json').read_bytes());assert q['status']=='PASS'and q['returncode']==0
 changes=q['source_changes'];assert len(changes)==5
 for name,row in changes.items():
  raw=(N/name).read_bytes();assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']
 for name,pin in q['original_method_and_product_pins'].items():assert hashlib.sha256((N/name).read_bytes()).hexdigest()==pin
 assert set(git('diff','--name-only').decode().splitlines())=={'tests/hia_distribution_fixture.py','tools/hia_selfhost_contract.py','MANIFEST.in'}
 shutil.copytree(Q,P)
 (P/'driver.py').write_bytes((W/'machine112-pin-successor-source-controls-v1.py').read_bytes())
 text="""# Explicit distribution-pin QA successor

The original a13b whole wheel and new matching cold campaign passed the actual PEP 517, pip, and installed 17+3+97 gates. The original MachineObject qualification then failed in component method 11 because its distribution fixture reconstructed 18 pin fields while the production builder and runtime already use all 20.

This change appends only the existing assembly canonicalizer and Core JSON resource identities, with explicit predecessor requirements, before the original exact pin comparison. It does not truncate the actual pin or remove any prior check. The full original fixture remains under tests/fixtures, and deleting the one exact 921-byte inserted block restores every original byte. All original 112 method bodies and the complete qualifier retain their a13b bytes and limits.

The new 11 source methods passed with 0 failures, errors or skips. They cover every original 10/11/12/14/15/16/18-field module/data profile, explicit 19/20-field profiles, all 15 original/new resource mutations, predecessor and missing-member refusal, changed/reordered/short/extra pin values, source template and transformation guards, and the full-file inverse relation. Synthetic ZIPs are explicitly unqualified and are not native execution evidence.

Only the fixture, its new controls, fixed original and two host inventory registrations change. No hepta runtime, HIA source, existing native authority, original gate method, or budget changes. The existing a13b product qualification is not relabelled as a new source-head cold campaign. A subsequent original Machine112 run must bind the unchanged real product/cold inputs separately from this explicit QA successor.

The preceding original 10-PASS/1-ERROR Machine112 run and unexecuted subsequent 51/50 groups remain in the earlier complete evidence packet.
"""
 (P/'README.md').write_text(text)
 expected=set(changes)
 for p in P.rglob('*'):
  s=p.lstat()
  if p.is_dir():p.chmod(0o755)
  else:
   assert stat.S_ISREG(s.st_mode)and s.st_nlink==1;p.chmod(0o644);expected.add(p.relative_to(N).as_posix())
 git('add','--sparse','--',*sorted(changes),P.relative_to(N).as_posix())
 actual=set(git('diff','--cached','--name-only','-z').decode().split('\0'))-{''}
 assert actual==expected
 r=subprocess.run(['git','-C',str(N),'diff','--cached','--check'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 (O/'diff-check.stdout').write_bytes(r.stdout);(O/'diff-check.stderr').write_bytes(r.stderr);assert r.returncode==0
 rows={}
 for name in sorted(expected):
  p=N/name;raw=p.read_bytes();rows[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'blob':git('hash-object','--no-filters',str(p)).decode().strip()}
 save('physical-files.json',rows)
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
