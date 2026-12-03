"""Regenerate one explicit source candidate; grant no native qualification."""
from pathlib import Path
import argparse,hashlib,io,json,os,re,stat,subprocess,sys,tarfile,time,traceback

BASE='7bf01686d70bf33a8b573bc88cfc08ab7de711d8'
BASE_TREE='7b7aae76c35346444daba504eb092c4b535d2f87'
OVERLAY_TREE='5f906055103a35df9122b1bc8e6364d67ce69072'
ROOT_COMMIT='10d5d035788cf61cad9db5cb83063d4d0e777fa7'
ROOT_PARENT='5622dafbcfa10ad0c6f99214994ee7dcf71523e0'
ROOT_PARENT_TREE='3987d656b5baf0138abe2ad8500f798a72bd45f5'
ROOTS=(
 ('hia-seed-assembly',2253647,'671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'),
 ('hia-seed-projector',418284,'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'),
 ('hia-seed-backend',150975,'d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'),
 ('hia-seed-filter-pack',14373,'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'),
 ('hia-cold-qualification-driver',515477,'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'),
 ('hia-independent-subprocess',155730,'85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'),
 ('hia-cold-process-owner',169691,'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'),
)

def require(ok,label):
 if not ok:raise ValueError(label)

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
         'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def write(path,raw,mode=0o600):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:
  os.fchmod(f.fileno(),mode);f.write(raw);f.flush();os.fsync(f.fileno())
 require(path.read_bytes()==raw,'whole written bytes '+str(path))
 return pin(raw)

def wire(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def stamp(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)]

def read(path):
 before=path.lstat();require(stat.S_ISREG(before.st_mode) and before.st_nlink==1,'ordinary single-link source')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  opened=os.fstat(fd);require(stamp(opened)==stamp(before),'opened source changed')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read()
  require(len(raw)==opened.st_size and stamp(os.fstat(fd))==stamp(opened) and stamp(path.lstat())==stamp(opened),'whole source changed while read')
  return raw,stamp(opened)
 finally:os.close(fd)

DEVELOPMENT_OUTPUTS=(
 'examples/hia_bootstrap/cold_build_plans/build-plan.json',
 'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
)

def preserve_development_outputs(source,out,preparation,label,tracked,git,report):
 # The original native producer owns exactly these two authoring side outputs.
 # They are not inputs in either the Git tree or the native source authority.
 # Preserve their whole bytes outside the checkout before removing only those
 # newly created paths. Every other untracked path remains a hard failure.
 raw=git('ls-files','--others','--exclude-standard','-z')
 paths=[x.decode('utf-8') for x in raw.split(b'\0') if x]
 report.setdefault('untracked_observations',{})[label]={'paths':paths,**write(out/(label+'-untracked.z'),raw)}
 require(len(paths)==len(set(paths)) and set(paths)==set(DEVELOPMENT_OUTPUTS),'only original native development outputs may be untracked')
 before=json.loads((preparation/'before-source-pins.json').read_bytes())
 after=json.loads((preparation/'after-source-pins.json').read_bytes())
 authority=json.loads((preparation/'source-manifest.json').read_bytes())
 prepared=json.loads((preparation/'report.json').read_bytes())
 require(prepared['passed'] and set(prepared['changed_development_artifacts'])==set(DEVELOPMENT_OUTPUTS),'original producer reports both development outputs')
 require(not set(DEVELOPMENT_OUTPUTS).intersection(tracked) and not set(DEVELOPMENT_OUTPUTS).intersection(authority),'development outputs are outside both source authorities')
 observed={}
 for name in DEVELOPMENT_OUTPUTS:
  require(name in before and before[name] is None,'development output did not exist before original producer')
  data,st=read(source/name)
  require({k:pin(data)[k] for k in ('bytes','sha256')}==after[name],'whole original development output identity')
  observed[name]={'pin':pin(data),'stat':st,'raw':data}
 # Read and admit both inputs before modifying either source path.
 for name,row in observed.items():
  destination=out/'development-artifacts'/label/name
  require(write(destination,row['raw'])==row['pin'],'whole external development output copy')
 for name,row in observed.items():
  data,st=read(source/name)
  require(st==row['stat'] and data==row['raw'],'development output changed before removal')
  (source/name).unlink()
 require(not git('ls-files','--others','--exclude-standard','-z'),'no unreviewed new source paths')
 result={name:row['pin'] for name,row in observed.items()}
 report.setdefault('preserved_development_outputs',{})[label]=result
 return result

def main():
 p=argparse.ArgumentParser()
 for name in ('source','observer','roots','output'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--native-python',type=Path,required=True)
 a=p.parse_args();source=a.source.resolve(strict=True);observer=a.observer.resolve(strict=True);roots=a.roots.resolve(strict=True);out=a.output.absolute()
 require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'isolated original authoring Python')
 require(source not in out.parents and out!=source and not out.exists(),'private external output')
 out.mkdir(mode=0o700,parents=True);start=time.monotonic();env=os.environ.copy()
 for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
 env.update(PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0')
 env['PATH']=str(Path(sys.executable).parent)+os.pathsep+env.get('PATH','')
 report={'schema':'hepta.unified-source-authoring.v1','passed':False,'base':BASE,'base_tree':BASE_TREE,'overlay_tree':OVERLAY_TREE,
         'scope':'Development source authoring, actual preseed and native contract production. No acceptance or installation qualification is transferred.',
         'native_acceptance_qualified':False,'whole_cold_qualified':False,'installed_qualified':False,'calls':[]}
 def git(*args,root=source):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=root,env=env,timeout=30)
 def save():
  raw=wire(report);tmp=out/'report.next';tmp.write_bytes(raw);os.replace(tmp,out/'report.json')
 def run(label,argv,timeout=1200):
  began=time.monotonic_ns();stdout=out/(label+'.stdout');stderr=out/(label+'.stderr')
  row={'label':label,'argv':argv,'original_or_explicit_authoring_timeout_seconds':timeout,'returncode':None}
  report['calls'].append(row);save();print('UNIFIED_AUTHORING_START',label,flush=True)
  with stdout.open('xb') as so,stderr.open('xb') as se:
   try:
    child=subprocess.run(argv,cwd=source,env=env,stdout=so,stderr=se,timeout=timeout);row['returncode']=child.returncode
   except BaseException as exc:
    row['error']={'type':type(exc).__name__,'message':str(exc)};raise
   finally:
    so.flush();se.flush();os.fsync(so.fileno());os.fsync(se.fileno())
    row.update(elapsed_nanoseconds=str(time.monotonic_ns()-began),stdout=pin(stdout.read_bytes()),stderr=pin(stderr.read_bytes()));save()
  print('UNIFIED_AUTHORING_TERMINAL',label,row['returncode'],row['elapsed_nanoseconds'],flush=True)
  require(row['returncode']==0,'original authoring command failed '+label)
 def tree_rows():
  rows={}
  for record in git('ls-tree','-r','-z',BASE).split(b'\0'):
   if not record:continue
   meta,name=record.split(b'\t',1);mode,kind,blob=meta.decode().split();name=name.decode()
   require(kind=='blob' and mode in ('100644','100755') and name not in rows and not name.startswith('/') and '..' not in Path(name).parts,'source tree shape')
   rows[name]={'git_mode':mode,'git_blob':blob}
  require(len(rows)==8595,'full U15 source count')
  return rows
 def inventory(tracked):
  rows={}
  for name,wanted in sorted(tracked.items()):
   raw,st=read(source/name);mode='100755' if int(st[2])&0o111 else '100644'
   require(mode==wanted['git_mode'],'source executable mode '+name)
   rows[name]={'git_mode':mode,**pin(raw),'stat':st}
  return rows
 def same_bytes(a,b):return all(a[n]['git_blob']==b[n]['git_blob'] and a[n]['git_mode']==b[n]['git_mode'] for n in a) and set(a)==set(b)
 try:
  require(git('rev-parse','HEAD').decode().strip()==BASE and git('rev-parse','HEAD^{tree}').decode().strip()==BASE_TREE,'exact U15 checkout')
  require(not git('status','--porcelain=v1'),'clean initial source')
  tracked=tree_rows();before=inventory(tracked)
  require(all(before[n]['git_blob']==tracked[n]['git_blob'] for n in tracked),'all 8595 original Git bytes')
  report['before_inventory']=write(out/'before-source-inventory.json',wire(before))
  run('source-python-version',[sys.executable,'--version'],30)
  run('native-author-python-version',[str(a.native_python),'--version'],30)
  manifest=json.loads((observer/'manifest.json').read_bytes());require(manifest['base']==BASE and manifest['overlay_tree']==OVERLAY_TREE,'manifest identity')
  overlay_paths=[]
  for row in manifest['files']:
   name=row['path'];raw,st=read(observer/'candidate'/name)
   require(pin(raw)==row['after'] and before[name]['git_blob']==row['before_git'],'full overlay bytes '+name)
   target=source/name;target.write_bytes(raw);target.chmod(0o755 if before[name]['git_mode']=='100755' else 0o644)
   require(read(target)[0]==raw,'actual overlay readback');overlay_paths.append(name)
  require(len(overlay_paths)==len(set(overlay_paths))==1,'exact one source-history author overlay')
  git('add','--',*overlay_paths)
  require(git('write-tree').decode().strip()==OVERLAY_TREE,'exact reviewed overlay Git tree')
  overlay=inventory(tracked);report['overlay_inventory']=write(out/'overlay-source-inventory.json',wire(overlay))
  require({n for n in tracked if before[n]['git_blob']!=overlay[n]['git_blob']}==set(overlay_paths),'only one source-history author overlay')
  run('normal-seed-front-author',[sys.executable,'-B','-m','tools.generate_hia_seed_front_bulk'])
  regenerated=inventory(tracked)
  report['normal_generator_inventory']=write(out/'normal-generator-source-inventory.json',wire(regenerated))
  report['normal_generator_mismatches']=[{'path':n,'expected':overlay[n],'actual':regenerated[n]} for n in sorted(tracked) if overlay[n]['git_blob']!=regenerated[n]['git_blob'] or overlay[n]['git_mode']!=regenerated[n]['git_mode']]
  save()
  require(same_bytes(overlay,regenerated),'normal generator did not reproduce exact tested two images and map')
  workflow=(source/'.github/workflows/hia-core.yml').read_bytes();require(pin(workflow)['git_blob']=='1f87493e01f73856efe7cc89de99f8f5554f287a','original Core workflow')
  match=re.search(r'      - name: Regenerate actual HIA sources\n        run: \|\n((?:          [^\n]*\n)+)',workflow.decode())
  require(match is not None,'one original generation loop')
  body=''.join(line[10:] for line in match.group(1).splitlines(keepends=True));components=body.split('for component in ',1)[1].split('; do',1)[0].split()
  require(len(components)==127 and len(set(components))==127,'127 original unique U15 generators')
  script=out/'original-core-generation.sh';report['original_generator_script']=write(script,body.encode(),0o500)
  run('original-127-generators-before-native-prepare',['/bin/bash',str(script)])
  require(same_bytes(overlay,inventory(tracked)),'original 127 source authoring changed reviewed overlay')
  run('core-only-source-shape',[sys.executable,'-B','tools/check_hia_core_only.py'])
  pre_native_untracked=git('ls-files','--others','--exclude-standard','-z');report['before_native_untracked']=write(out/'before-native-untracked.z',pre_native_untracked)
  require(not pre_native_untracked,'no untracked paths before original native preparation')
  require(git('rev-parse','HEAD',root=roots).decode().strip()==ROOT_COMMIT,'fixed root checkout')
  commit=git('cat-file','commit',ROOT_COMMIT,root=roots)
  require([x.split()[1] for x in commit.decode().splitlines() if x.startswith('parent ')]==[ROOT_PARENT],'original root commit parent')
  require(git('rev-parse',ROOT_PARENT+'^{tree}',root=roots).decode().strip()==ROOT_PARENT_TREE,'original root parent tree')
  root_dir=out/'original-roots';root_dir.mkdir(mode=0o700);root_rows=[]
  for name,size,digest in ROOTS:
   member='native/bootstrap/linux-x86_64/bin/'+name;blob=git('rev-parse',ROOT_COMMIT+':'+member,root=roots).decode().strip();raw=git('cat-file','blob',blob,root=roots)
   require(pin(raw)=={'bytes':size,'sha256':digest,'git_blob':blob},'complete original native root '+name)
   path=root_dir/name;write(path,raw,0o500);root_rows.append({'name':name,'path':str(path),'bytes':size,'sha256':digest})
  root_receipt={'schema':'hepta.hia.native-cold-bootstrap-inputs.v1','historical_qualification_reused':False,'bootstrap':root_rows}
  write(root_dir/'original-roots.json',wire(root_receipt));write(root_dir/'original-commit.txt',commit)
  run('original-53-preseed',[str(a.native_python),'-I','-B','tools/hia_native_cold_preseed.py','--source',str(source),'--output',str(out/'preseed'),'--root-receipt',str(root_dir/'original-roots.json')])
  seeds=json.loads((out/'preseed/report.json').read_bytes());require(seeds['passed'] and len(seeds['sources'])==14 and len(seeds['invocations'])==53,'complete original preseed')
  prepare=[str(a.native_python),'-I','-B','tools/hia_native_cold_prepare.py','--source',str(source),'--base',BASE,'--preseed',str(out/'preseed')]
  run('original-native-source-preparation',prepare+['--output',str(out/'preparation')])
  prep=json.loads((out/'preparation/report.json').read_bytes());require(prep['passed'] and prep['source_count']==1897 and prep['phase_count']==60 and prep['qualification_nodes']==479882,'original complete authority preparation')
  run('native-contract-check',[sys.executable,'-B','tools/generate_hia_selfhost_contract.py','--check'])
  run('language-inventory',[sys.executable,'-B','tests/test_hia_selfhost_language_coverage.py','--generate-inventory'])
  run('opcode-catalog-generation',[sys.executable,'-B','tools/generate_hia_catalog.py'])
  run('opcode-catalog-check',[sys.executable,'-B','tools/generate_hia_catalog.py','--check'])
  development_first=preserve_development_outputs(source,out,out/'preparation','first-preparation',tracked,git,report)
  prepared=inventory(tracked)
  for name in manifest['protected_u14_paths']:require(prepared[name]['git_blob']==before[name]['git_blob'],'preserved cumulative U14 change '+name)
  for row in manifest['files']:require(prepared[row['path']]['git_blob']==row['after']['git_blob'],'exact qualified overlay retained')
  for name in ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json','docs/HIA_COLD_NATIVE_SOURCE_FILES.json'):require(prepared[name]['git_blob']==before[name]['git_blob'],'unchanged authority membership '+name)
  git('add','--update');prepared_tree=git('write-tree').decode().strip()
  run('original-127-generators-final',['/bin/bash',str(script)])
  run('original-native-source-preparation-fixed-point',prepare+['--output',str(out/'preparation-fixed-point')])
  fixed=json.loads((out/'preparation-fixed-point/report.json').read_bytes());require(fixed['passed'] and not fixed['changed_sources'],'native source generation fixed point')
  development_fixed=preserve_development_outputs(source,out,out/'preparation-fixed-point','fixed-point-preparation',tracked,git,report)
  require(development_first==development_fixed,'both original development outputs regenerate byte exactly')
  require(not git('diff','--name-only') and git('write-tree').decode().strip()==prepared_tree,'entire staged source fixed point')
  after=inventory(tracked);require(same_bytes(prepared,after),'whole 8595-source fixed point')
  changed=[n for n in tracked if before[n]['git_blob']!=after[n]['git_blob']]
  archive=out/'changed-source.tar.gz'
  with tarfile.open(archive,'w:gz',compresslevel=6) as tar:
   for name in sorted(changed):
    raw,st=read(source/name);require(pin(raw)['git_blob']==after[name]['git_blob'],'exported source identity')
    info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o755 if after[name]['git_mode']=='100755' else 0o644;info.mtime=0;info.uid=0;info.gid=0
    tar.addfile(info,io.BytesIO(raw))
  diff=git('diff','--binary',BASE,'--');write(out/'complete-source.diff',diff)
  report.update(after_inventory=write(out/'after-source-inventory.json',wire(after)),candidate_tree=prepared_tree,
                changed_files=[{'path':n,'before':before[n],'after':after[n]} for n in sorted(changed)],
                source_count=len(after),changed_archive=pin(archive.read_bytes()),original_preseed_calls=53,
                original_generators=components,source_authority_membership_unchanged=True,source_fixed_point=True,
                actual_native_preseed_and_contract_executed=True,passed=True)
 except BaseException as exc:
  report.update(error_type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc())
  try:
   if 'tracked' in locals() and 'before' in locals():
    untracked_failure=git('ls-files','--others','--exclude-standard','-z')
    report['failure_untracked']={'paths':[x.decode('utf-8') for x in untracked_failure.split(b'\0') if x],**write(out/'failure-untracked.z',untracked_failure)}
    failed=inventory(tracked);report['failure_inventory']=write(out/'failure-source-inventory.json',wire(failed))
    report['failure_changed_files']=[{'path':n,'before':before[n],'after':failed[n]} for n in sorted(tracked) if before[n]['git_blob']!=failed[n]['git_blob'] or before[n]['git_mode']!=failed[n]['git_mode']]
    report['failure_diff']=write(out/'failure-complete-source.diff',git('diff','--binary',BASE,'--'))
    with tarfile.open(out/'failure-changed-source.tar.gz','w:gz',compresslevel=6) as tar:
     for row in report['failure_changed_files']:
      name=row['path'];raw,st=read(source/name);require(pin(raw)['git_blob']==failed[name]['git_blob'],'failed export source identity')
      info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o755 if failed[name]['git_mode']=='100755' else 0o644;info.mtime=0;info.uid=0;info.gid=0
      tar.addfile(info,io.BytesIO(raw))
    report['failure_changed_archive']=pin((out/'failure-changed-source.tar.gz').read_bytes())
  except BaseException as preservation_error:
   report['failure_preservation_error']={'type':type(preservation_error).__name__,'message':str(preservation_error)}
  raise
 finally:
  report['elapsed_seconds']=time.monotonic()-start;save()
  print('UNIFIED_SOURCE_AUTHORING_RESULT',json.dumps({'passed':report['passed'],'seconds':report['elapsed_seconds'],'candidate_tree':report.get('candidate_tree'),'changed_count':len(report.get('changed_files',[]))}),flush=True)

if __name__=='__main__':main()
