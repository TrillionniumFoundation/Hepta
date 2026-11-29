from pathlib import Path
import hashlib,json,os,stat,subprocess,time,traceback
os.umask(0o022)
B=Path('/home/qian-qi/hia-strict-native-wheel-343c-rog-20261128-2ac5')
I=B/'incoming-sqlite-default-2d9b'
O=B/'sqlite-default-native-source-preparation-v1';O.mkdir(mode=0o700)
R=B/'repository.git';S=B/'source-sqlite-default-b045'
HEAD='2d9b73a382d1f050f60ea090362c5d0118e711c9';TREE='c0eb5e2beb24d9a675376df22fe58beacae32c7a';BASE='b045f4ca0d4e09ebacc79ca7b48cdfb909ba9ffc'
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','PYTHONDONTWRITEBYTECODE':'1'}
for key in ('PYTHONPATH','PYTHONHOME'):env.pop(key,None)
temporary=B/'sqlite-default-author-temporary-v1';temporary.mkdir(mode=0o700);env['TMPDIR']=str(temporary)
report={'status':'RUNNING','source_head':HEAD,'source_tree':TREE,'source_base':BASE,'calls':[],'whole_cold_qualified':False,'default_qualified':False}
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def save():(O/'result.json').write_bytes(enc(report))
def pin(p):
 before=p.lstat();assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and p.resolve(strict=True)==p
 ident=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 digest=hashlib.sha256()
 with p.open('rb') as stream:
  assert ident(os.fstat(stream.fileno()))==ident(before)
  while raw:=stream.read(1<<20):digest.update(raw)
  assert ident(os.fstat(stream.fileno()))==ident(before)
 assert ident(p.lstat())==ident(before)
 return {'bytes':before.st_size,'sha256':digest.hexdigest(),'mode':stat.S_IMODE(before.st_mode)}
def run(label,argv,limit=120):
 t=time.monotonic();row={'label':label,'argv':list(map(str,argv)),'timeout_s':limit};report['calls'].append(row);save();print('BEGIN',label,flush=True)
 with (O/(label+'.stdout')).open('xb') as out,(O/(label+'.stderr')).open('xb') as err:
  child=subprocess.Popen(row['argv'],cwd=S,env=env,stdout=out,stderr=err)
  row['pid']=child.pid;save()
  try:rc=child.wait(timeout=limit)
  except BaseException:
   child.kill();child.wait();raise
 row.update(returncode=rc,seconds=time.monotonic()-t);save();print('END',label,rc,row['seconds'],flush=True)
 assert rc==0,(label,rc)
 return (O/(label+'.stdout')).read_bytes()
def git(*args):return ['/usr/bin/git','-c','gc.auto=0','-c','maintenance.auto=false','-c','pack.threads=2','-C',str(S),*args]
started=time.monotonic()
try:
 assert not (R/'shallow').exists() and not (R/'objects/info/alternates').exists()
 assert run('initial-head',git('rev-parse','HEAD'),30).decode().strip()==BASE
 assert run('initial-clean',git('status','--porcelain=v1'),60)==b''
 bundle=I/'sqlite-default-full-cold-source.bundle';bp=pin(bundle)
 assert bp['bytes']==81182 and bp['sha256']=='c6fa0413d935d4322c8844613c66a1d289daeb7845db5f05be431b984a6da895'
 run('bundle-verify',git('bundle','verify',str(bundle)),120)
 run('normal-fetch',git('fetch','--no-tags','--no-auto-maintenance',str(bundle),'refs/heads/codex/hia-sqlite-default-package-20261129-2ac5:refs/heads/sqlite-default-2d9b-owned'),120)
 run('normal-checkout',git('checkout','--detach',HEAD),120)
 assert run('source-tree',git('rev-parse','HEAD^{tree}'),30).decode().strip()==TREE
 tree=run('tracked-source',git('ls-tree','-rz','--full-tree',HEAD),60)
 entries={}
 for line in tree.split(b'\0'):
  if not line:continue
  header,name=line.split(b'\t',1);mode,kind,oid=header.decode().split()
  assert kind=='blob' and mode in ('100644','100755')
  entries[name.decode()]={'git_blob':oid,'mode':0o755 if mode=='100755' else 0o644}
 old=json.loads((B/'incoming-sqlite-default-b045/source-manifest.json').read_bytes())
 before={}
 for name,entry in entries.items():
  observed=pin(S/name);assert observed['mode']==entry['mode'],name
  if name in old and old[name]['git_blob']==entry['git_blob']:
   assert observed['bytes']==old[name]['bytes'] and observed['sha256']==old[name]['sha256'],name
  else:
   raw=subprocess.check_output(git('cat-file','blob',entry['git_blob']),env=env)
   assert observed['bytes']==len(raw) and observed['sha256']==hashlib.sha256(raw).hexdigest(),name
  before[name]={**entry,**observed}
 (O/'source-before.json').write_bytes(enc(before))
 authority=(S/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes();paths=json.loads(authority)['paths'];assert len(paths)==1495
 roots=B/'sqlite-default-b045-migration-proof/bootstrap-inputs.json'
 for row in json.loads(roots.read_bytes())['bootstrap']:
  observed=pin(Path(row['path']));assert all(observed[k]==row[k]for k in ('bytes','sha256'))
 report.update(source_files=len(before),source_bytes=sum(r['bytes']for r in before.values()),source_authority_sha256=hashlib.sha256(authority).hexdigest());save()
 run('original-preseed',['/usr/bin/python3','-B',str(S/'tools/hia_native_cold_preseed.py'),'--source',str(S),'--output',str(O/'preseed'),'--root-receipt',str(roots)],600)
 run('original-prepare',['/usr/bin/python3','-B',str(S/'tools/hia_native_cold_prepare.py'),'--source',str(S),'--base',HEAD,'--preseed',str(O/'preseed'),'--output',str(O/'prepare')],600)
 prep=json.loads((O/'prepare/report.json').read_bytes())
 assert prep['passed'] is True and prep['source_count']==1495 and prep['phase_count']==60 and prep['qualification_nodes']==479882
 assert prep['plan_regeneration_twice_exact'] is True and (S/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes()==authority
 changes={};after={}
 for name,entry in entries.items():
  observed=pin(S/name);after[name]={**entry,**observed}
  if observed!={k:before[name][k]for k in ('bytes','sha256','mode')}:
   changes[name]={'before':before[name],'after':after[name]}
 allowed=set(paths)|{'docs/HIA_COLD_NATIVE_SOURCE_FILES.json','docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json','examples/hia_bootstrap/cold_report_admit.hepta'}
 assert set(changes)<=allowed,sorted(set(changes)-allowed)
 native_changes={name for name in changes if name in paths}
 assert native_changes==set(prep['changed_sources']),(sorted(native_changes),prep['changed_sources'])
 if 'examples/hia_bootstrap/cold_report_admit.hepta' in changes:
  assert (S/'examples/hia_bootstrap/cold_report_admit.hepta').read_bytes()==(S/'examples/hia_bootstrap/source_release_cold_admit.hepta').read_bytes()
 for name,row in changes.items():
  oldraw=subprocess.check_output(git('cat-file','blob',row['before']['git_blob']),env=env)
  for role,raw in [('before',oldraw),('after',(S/name).read_bytes())]:
   target=O/'changed-sources'/role/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);target.chmod(row[role]['mode'])
   assert pin(target)=={k:row[role][k]for k in ('bytes','sha256','mode')}
 (O/'source-after.json').write_bytes(enc(after));(O/'changed-source-pins.json').write_bytes(enc(changes))
 assert run('terminal-head',git('rev-parse','HEAD'),30).decode().strip()==HEAD
 diff=run('whole-git-diff',git('diff','--name-only'),60).decode().splitlines();assert set(diff)==set(changes)
 run('whole-git-diff-check',git('diff','--check'),60)
 report.update(status='ORIGINAL_NATIVE_SOURCE_PREPARATION_PASS',changed_sources=sorted(changes),native_changed_sources=sorted(native_changes),native_source_count=1495,source_contract_sha256=pin(S/'docs/HIA_SELFHOST_CORE_SUPPORT.json')['sha256'],seconds=time.monotonic()-started,original_preseed_passed=True,original_prepare_passed=True)
 save();print(json.dumps(report,sort_keys=True),flush=True)
except BaseException:
 report.update(status='FAIL',error=traceback.format_exc(),seconds=time.monotonic()-started);save();raise
