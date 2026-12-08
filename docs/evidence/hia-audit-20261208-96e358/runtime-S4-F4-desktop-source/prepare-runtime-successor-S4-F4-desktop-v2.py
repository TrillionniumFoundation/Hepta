from pathlib import Path
import hashlib, json, os, stat, subprocess, sys, time, traceback

BASE=Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
CACHE=BASE/'runtime-final-C-v1'
OLD=BASE/'runtime-published-C-reference-v2'
REPO=BASE/'runtime-successor-S4-F4-v2'
OUT=BASE/'runtime-successor-S4-F4-source-v2'
OLD_INPUTS=BASE/'runtime-final-C-source-v1/INPUTS.json'
OLD_RESULT=BASE/'runtime-final-C-source-v1/RESULT.json'
PUBLICATION_RESULT=BASE/'runtime-successor-S4-F4-publication-v3/RESULT.json'
OBJECTS=BASE/'runtime-successor-S4-F4-publication-v3/repository.git/objects'
COMMIT='73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1'
TREE='80735d70ccf6729b449a769de3fad19449752779'
C4='45b28f2bdd87757f03ad1c78db82964402064398'
C4_TREE='8f39d4fba6594f6b6a818e1aef865242d73eaf28'
PARENTS=['45b28f2bdd87757f03ad1c78db82964402064398']
os.umask(0o022)
ENV=dict(os.environ)
ENV.update(PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',LANG='C',LC_ALL='C')
for name in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG_COUNT','PYTHONHOME','PYTHONPATH','LD_PRELOAD'):
 ENV.pop(name,None)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def ident(s):return [s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns]
def take(p):
 before_path=p.lstat()
 assert stat.S_ISREG(before_path.st_mode) and before_path.st_nlink==1
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as stream:
  before=os.fstat(stream.fileno());assert ident(before)==ident(before_path)
  raw=stream.read(before.st_size+1);after=os.fstat(stream.fileno())
 assert ident(before)==ident(after)==ident(p.lstat()) and len(raw)==before.st_size
 return raw,ident(after)
def write(path,data):path.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
def capture(root,expected,physical):
 found=set();dirs={}
 for directory,names,files in os.walk(root,followlinks=False):
  if Path(directory)==root:names.remove('.git')
  for name in names:
   path=Path(directory)/name;s=path.lstat();assert stat.S_ISDIR(s.st_mode) and not path.is_symlink()
   dirs[path.relative_to(root).as_posix()]=ident(s)
  found.update((Path(directory)/name).relative_to(root).as_posix() for name in files)
 assert found==set(expected)
 actual={}
 for name,row in sorted(expected.items()):
  raw,observed=take(root/name)
  assert pin(raw)=={key:row[key] for key in ('bytes','sha256')},name
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob'],name
  assert stat.S_IMODE(observed[3])==int(row['mode'][-3:],8),name
  if physical:assert observed==row['physical'],name
  actual[name]={key:row[key] for key in ('bytes','sha256','git_blob','mode')};actual[name]['physical']=observed
 return actual,dirs

def main():
 OUT.mkdir(mode=0o700);(OUT/'logs').mkdir(mode=0o700)
 start=time.monotonic();deadline=start+1200
 report={'schema':'hia.audit.final-runtime-desktop-source-preparation.v1','status':'PREPARING','commit':COMMIT,'tree':TREE,'parents':PARENTS,'reference_commit':C4,'reference_tree':C4_TREE,'files':30976,'bytes':1222398886,'commands':[],'claims':{'source_preparation_only':True,'fresh_source_copy':True,'compiled_target_or_test_results_reused':False,'final_release_qualified':False,'main_or_production_changed':False}}
 owner=None;old_capture=None;inputs_before={};cache_identity=None;reference_manifest=None
 def save():write(OUT/'RESULT.json',report)
 def run(label,args,root=REPO):
  row={'label':label,'args':args};report['commands'].append(row);began=time.monotonic()
  with (OUT/'logs'/(label+'.log')).open('wb') as out:
   try:ns['run_owned_workflow_step'](owner,args,cwd=root,env=ENV,stdout=out,stderr=subprocess.STDOUT,deadline=deadline,row=row)
   finally:row['wall_seconds']=time.monotonic()-began
  raw=(OUT/'logs'/(label+'.log')).read_bytes();row['log']=pin(raw);save();return raw
 def git(label,*args,root=REPO):return run(label,['git','--no-replace-objects','-C',str(root),*args],root)
 save()
 try:
  owner_path=BASE/'runtime_workflow_owner_v2.py';owner_raw,_=take(owner_path)
  assert pin(owner_raw)=={'bytes':7896,'sha256':'62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f'}
  ns={'__name__':'final_desktop_source_owner','__file__':str(owner_path)};exec(compile(owner_raw,str(owner_path),'exec',dont_inherit=True),ns);owner=ns['WorkflowProcessOwner']()
  v=os.statvfs(BASE);report['initial_available_bytes']=v.f_bavail*v.f_frsize;assert report['initial_available_bytes']>8*(1<<30)
  expected_pins={OLD_INPUTS:{'bytes':12857622,'sha256':'8bbf701af38048d2f24e9c00ac12ac4906036da57a78a2126bd14416c8b2e947'},OLD_RESULT:{'bytes':18555,'sha256':'f4e910f6887881ac76ec1f02e259094a888c8e395d8a3c9d71141bf145c06c38'},PUBLICATION_RESULT:{'bytes':22833,'sha256':'f1c547171f37ce127bb667ef6b95e1701382d25bdeac9f0672857cce0c37627b'}}
  for path,required in expected_pins.items():
   raw,identity=take(path);assert pin(raw)==required;inputs_before[str(path)]={'pin':pin(raw),'physical':identity}
  report['inputs_before']=inputs_before
  expected=json.loads(OLD_INPUTS.read_bytes());assert len(expected)==30976 and sum(row['bytes'] for row in expected.values())==1222398886
  cache_identity=git('existing-cache-identity-before','rev-parse','HEAD','HEAD^{tree}',root=CACHE).decode().splitlines()
  assert cache_identity==[C4,C4_TREE]
  assert not OLD.exists(),'fresh reference destination already exists'
  run('initialize-fresh-reference-repository',['git','init','--quiet',str(OLD)],OUT)
  (OLD/'.git/objects/info/alternates').write_text(str(OBJECTS)+'\n')
  assert git('reference-cache-nonshallow','rev-parse','--is-shallow-repository',root=CACHE).decode().strip()=='false' and not (CACHE/'.git/shallow').exists()
  reference_raw=git('reference-raw-commit','cat-file','commit',C4,root=OLD)
  assert hashlib.sha1(b'commit '+str(len(reference_raw)).encode()+b'\0'+reference_raw).hexdigest()==C4
  reference_headers=reference_raw.split(b'\n\n',1)[0].decode().splitlines()
  assert [line[5:] for line in reference_headers if line.startswith('tree ')]==[C4_TREE]
  assert [line[7:] for line in reference_headers if line.startswith('parent ')]==['512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8','69b34953bc4fd3bedc2170374a993df08c2fad69']
  reference_rows=git('reference-complete-tree','ls-tree','-rz',C4,root=OLD);reference_tree={}
  for row in reference_rows.split(b'\0'):
   if not row:continue
   meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();assert kind=='blob';reference_tree[name.decode()]={'git_blob':oid,'mode':mode}
  assert reference_tree=={name:{key:row[key] for key in ('mode','git_blob')} for name,row in expected.items()}
  git('checkout-fresh-exact-reference','checkout','--detach',C4,root=OLD)
  fresh_reference=capture(OLD,expected,False)
  reference_manifest=OUT/'REFERENCE_INPUTS.json';write(reference_manifest,fresh_reference[0]);reference_manifest_before=take(reference_manifest)
  expected=fresh_reference[0]
  report['fresh_reference']={'root':str(OLD),'commit':C4,'tree':C4_TREE,'logical_source_manifest':expected_pins[OLD_INPUTS],'physical_manifest':pin(reference_manifest_before[0]),'old_physical_identity_relabelled':False,'compiled_outputs_copied':False,'complete_roster':len(expected)}
  report['existing_cache_scope']='Only actual Git HEAD/tree/nonshallow state and verified object bytes are used. Old worktree extra files remain untouched and are not accepted as a pure source checkout.'
  assert git('reference-head','rev-parse','HEAD',root=OLD).decode().strip()==C4
  assert git('reference-tree','rev-parse','HEAD^{tree}',root=OLD).decode().strip()==C4_TREE
  assert not git('reference-clean','status','--porcelain','--untracked-files=all',root=OLD).strip()
  old_capture=capture(OLD,expected,True)
  report['reference_full_physical_manifest']=pin((json.dumps(old_capture[0],sort_keys=True,indent=2)+'\n').encode())
  assert not REPO.exists(),'fresh final source destination already exists'
  run('initialize-new-final-repository',['git','init','--quiet',str(REPO)],OUT)
  (REPO/'.git/objects/info/alternates').write_text(str(OBJECTS)+'\n')
  if (OLD/'.git/shallow').exists():
   shallow,_=take(OLD/'.git/shallow');(REPO/'.git/shallow').write_bytes(shallow);report['copied_actual_shallow_boundary']=pin(shallow)
  else:report['copied_actual_shallow_boundary']=None
  publication=json.loads(take(PUBLICATION_RESULT)[0])
  assert publication['status']=='PUBLISHED_EXACT_RAW_COMMIT' and publication['commit']==COMMIT and publication['tree']==TREE and publication['parents']==PARENTS
  assert publication['reference_head_tree_shallow_unchanged'] is True and publication['reference_nonshallow_verified'] is True
  for command in publication['commands']:
   assert command['exit_code']==0 and command['process_ownership']['complete'] and command['process_ownership']['live_children_killed']==[]
  for field in ('process_cleanup_before_receipt_reread','terminal_process_ownership'):
   assert publication[field]['complete'] and publication[field]['live_children_killed']==[]
  report['published_object_cache']=str(OBJECTS)
  raw=git('complete-final-raw-commit','cat-file','commit',COMMIT)
  assert pin(raw)=={'bytes':591,'sha256':'76098c08f4f44bb1f915b0dd11c123c3df3d4b18fbdbc07bbe751d3c1c54b45e'}
  assert hashlib.sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==COMMIT
  headers=raw.split(b'\n\n',1)[0].decode().splitlines();assert [s[5:] for s in headers if s.startswith('tree ')]==[TREE]
  assert [s[7:] for s in headers if s.startswith('parent ')]==PARENTS
  (OUT/'COMMIT.raw').write_bytes(raw);report['raw_commit']=pin(raw)
  changes={'.github/hia-current-native-candidate.json':('ddb225aa5e63f2f4fd33f849669c1664003ba8373ecb9dbdb8fc8c2c17bc6aff',375),'.github/hia-common-source-tuple.json':('71936e94e76748d295aeff01570cd1d64fae9e26ed16e99430f6422e37991067',764)}
  updated={name:dict(row) for name,row in expected.items()}
  changed=git('exact-current-path-delta','diff','--name-only',C4,COMMIT).decode().splitlines();assert changed==sorted(changes)
  report['tuple_changes']={}
  for number,(name,(sha,size)) in enumerate(sorted(changes.items())):
   value=git('current-tuple-%d'%number,'show',COMMIT+':'+name)
   assert pin(value)=={'bytes':size,'sha256':sha}
   if name.endswith('hia-common-source-tuple.json'):
    old_tuple=take(OLD/name)[0]
    assert json.loads(value)['historical_references']==json.loads(old_tuple)['historical_references']
    assert value.split(b'  "historical_references": ',1)[1]==old_tuple.split(b'  "historical_references": ',1)[1]
   updated[name].update(bytes=len(value),sha256=sha,git_blob=hashlib.sha1(b'blob '+str(len(value)).encode()+b'\0'+value).hexdigest())
   report['tuple_changes'][name]={'before':{key:expected[name][key] for key in ('bytes','sha256','git_blob','mode')},'after':{key:updated[name][key] for key in ('bytes','sha256','git_blob','mode')}}
  rows=git('complete-current-tree','ls-tree','-rz',COMMIT);tree_map={}
  for row in rows.split(b'\0'):
   if not row:continue
   meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();assert kind=='blob';tree_map[name.decode()]={'git_blob':oid,'mode':mode}
  assert tree_map=={name:{key:row[key] for key in ('mode','git_blob')} for name,row in updated.items()}
  git('checkout-exact-final-source','checkout','--detach',COMMIT)
  mode_changes=[]
  for name,row in updated.items():
   value,identity=take(REPO/name);assert pin(value)=={key:row[key] for key in ('bytes','sha256')}
   mode=int(row['mode'][-3:],8)
   if stat.S_IMODE(identity[3])!=mode:os.chmod(REPO/name,mode,follow_symlinks=False);mode_changes.append(name)
  current=capture(REPO,updated,False)
  write(OUT/'INPUTS.json',current[0]);report['input_manifest']=pin((OUT/'INPUTS.json').read_bytes())
  assert not git('final-clean-source','status','--porcelain','--untracked-files=all').strip()
  assert git('final-head','rev-parse','HEAD').decode().strip()==COMMIT
  assert capture(REPO,current[0],True)==current
  assert not (REPO/'target').exists() and not (REPO/'build').exists()
  assert time.monotonic()<=deadline
  report.update(status='READY_PRIVATE_FINAL_RUNTIME_SOURCE',full_git_tree_and_all_physical_members_verified=True,two_full_final_source_captures_identical=True,mode_normalization_after_full_byte_verification=mode_changes)
 except BaseException as error:
  report['status']='FAILED';report['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
 finally:
  report['process_cleanup_before_source_reread']=owner.finish() if owner else {'complete':False}
  try:
   if old_capture is not None:
    assert capture(OLD,expected,True)==old_capture;report['reference_source_unchanged']=True
   if reference_manifest is not None:
    assert take(reference_manifest)==reference_manifest_before;report['fresh_reference_manifest_unchanged']=True
   if cache_identity is not None:
    report['existing_cache_head_tree_unchanged']=git('existing-cache-identity-after','rev-parse','HEAD','HEAD^{tree}',root=CACHE).decode().splitlines()==cache_identity
    assert report['existing_cache_head_tree_unchanged']
   inputs_after={}
   for name in inputs_before:
    value,identity=take(Path(name));inputs_after[name]={'pin':pin(value),'physical':identity}
   report['inputs_after']=inputs_after;report['inputs_unchanged']=inputs_after==inputs_before;assert inputs_after==inputs_before
  except BaseException as error:
   report['status']='FAILED';report['terminal_source_error']={'type':type(error).__name__,'message':str(error)}
  report['terminal_process_ownership']=owner.finish() if owner else {'complete':False}
  for key in ('process_cleanup_before_source_reread','terminal_process_ownership'):
   if not report[key]['complete'] or report[key].get('live_children_killed'):report['status']='FAILED'
  if owner and owner.signals:report['status']='FAILED'
  report['wall_seconds']=time.monotonic()-start;save()
  print(json.dumps({'status':report['status'],'commit':COMMIT,'tree':TREE,'result':pin((OUT/'RESULT.json').read_bytes()),'error':report.get('error')},sort_keys=True),flush=True)
 return 0 if report['status']=='READY_PRIVATE_FINAL_RUNTIME_SOURCE' else 1
if __name__=='__main__':sys.exit(main())
