"""Prepare an isolated four-file Rust contract overlay on exact private Runtime767.

No new commit/ref, source/cold pair, native source admission or product is
created. The complete old source remains independently sealed. The output
retains HEAD767 plus exactly four staged changes for a separate 19-test owner.
"""
from pathlib import Path
import argparse, hashlib, json, os, re, stat, subprocess, sys, time, traceback

BASE=Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
OLD=BASE/'runtime-successor-after-clean73-v2/source'
OLD_REPORT=BASE/'runtime-successor-after-clean73-v2/RESULT.json'
OLD_MAP=BASE/'runtime-successor-after-clean73-v2/INPUTS_AFTER.json'
OWNER=BASE/'runtime_workflow_owner_v2.py'
OUT=BASE/'runtime-mcp-typed-v3-contract-preparation-v2'
REPO=OUT/'source'
BASE_HEAD='767f97a6d224611545b3e0f41c379ad326c5916a'
BASE_TREE='4e4ba027318c86545daaaacf4bb9aad1c8da5b0c'
BASE_PARENTS=['73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1']
PINS={
 'old_report':(52389,'41d5a5f96adabcba7c0a39f5a0a950a76974be482a1847cfbb4932020397ee06'),
 'old_map':(12828953,'ced6159f27b18a8b7c271b89cb94a4d8c5d6787379c7abfcb171f3ab037fb3d0'),
 'owner':(7896,'62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f')}
PAYLOADS={
 'src/mcp/hia_tool_catalog.json':('catalog.json',234631,'ef5f340c5cfb09855528cc3183b96171669aa0f3ca7c10336657573eb86fce58'),
 'src/mcp/server.rs':('server.rs',199746,'2b235581513774df35c8c25c02fadaf156018f8a80f897fb9fb3412937f29935'),
 'deploy/contracts/hepta-hia-agent-native-v1.json':('contract.json',233695,'b8b6a050519e1f65d07642aac1c5c1a01d15b4da10fa1951288088e87e9152ce'),
 'src/mcp/hia_contract_tests.rs':('tests.rs',17262,'b137a852feb53fee4f02e24d514ba14f8632df77448bda1a7d639fdc23fbf72f')}
STORES=(
 (BASE/'runtime-successor-after-clean73-v2/source/.git/objects','63620f80dd9b1f486f87e27d516acb525f2727f0f5d6a14490afc2c35924528f'),
 (BASE/'runtime73-clean-reference-v1/source/.git/objects','15acd0c33fc1f2086d43b70b31de40823b589da9e3a227415facff50227e2196'),
 (BASE/'runtime-successor-S4-F4-publication-v3/repository.git/objects','dbd0320288dc8cf4c0f0571720f4c7693cebfb04cd12671771b127ea41ce2e98'),
 (BASE/'runtime-final-C-v1/.git/objects','d2079514745a25592ac3487aef069bf086e8f93670c8fb152c264322fcf64f2c'),
 (BASE/'runtime-main-convergence-author-C4/.git/objects','4f03b5d37c85b6e040f9c04288a055c6228a49494c5167062dd072cc9ddc8e30'),
 (BASE/'runtime-main-convergence-author-C3/.git/objects','2fc23ddaad6d8b0262789a02148f93810a4cfb727532d091689b9fd95c562a67'),
 (BASE/'runtime-main-convergence-author-C2-v2/.git/objects','54e39a970233244a1de0fc6b9ce2ead01c0f15146f925bcd78518b109ff8b53f'),
 (BASE/'runtime-main-convergence-private-v2/.git/objects',None))
QUALIFICATION_SECONDS=1200
FAILED_EVIDENCE_SECONDS=60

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

def parse(raw):
 def pairs(values):
  result={}
  for key,value in values:
   assert key not in result,'duplicate JSON field: '+key
   result[key]=value
  return result
 def nonfinite(value):raise ValueError('non-finite JSON number: '+value)
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=nonfinite)

def hex_id(value,count):
 return type(value) is str and re.fullmatch('[0-9a-f]{%d}'%count,value) is not None and value!='0'*count

def object_id(kind,raw):
 return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def commit_identity(raw):
 assert b'\n\n' in raw
 lines=raw.split(b'\n\n',1)[0].decode('utf-8').splitlines()
 trees=[line[5:] for line in lines if line.startswith('tree ')]
 parents=[line[7:] for line in lines if line.startswith('parent ')]
 assert len(trees)==1 and hex_id(trees[0],40) and all(hex_id(x,40) for x in parents)
 return {'commit':object_id('commit',raw),'tree':trees[0],'parents':parents}

def tree_identity(rows):
 root={}
 for path,row in rows.items():
  pieces=path.split('/');node=root
  for name in pieces[:-1]:
   if name not in node:node[name]={}
   assert type(node[name]) is dict,'file/directory prefix collision'
   node=node[name]
  assert pieces[-1] not in node
  node[pieces[-1]]=(row['git_mode'],row['git_blob'])
 def walk(node):
  chunks=[]
  for name,value in sorted(node.items(),key=lambda item:item[0].encode('utf-8')+(b'/' if type(item[1]) is dict else b'')):
   assert '\0' not in name and '/' not in name
   mode,oid=('40000',walk(value)) if type(value) is dict else value
   chunks.append(mode.encode()+b' '+name.encode('utf-8')+b'\0'+bytes.fromhex(oid))
  return object_id('tree',b''.join(chunks))
 return walk(root)

def owner_complete(value):
 assert value['complete'] is True and value['observed_echild'] is True
 assert value['cleanup_budget_seconds']==3 and 0<=value['elapsed_seconds']<=3
 for field in ('errors','interrupted_signals','live_children_killed','remaining_direct_children'):
  assert value[field]==[]
 assert value['external_operator_unit_cleanup_required'] is False

def check_time(deadline):
 if time.monotonic()>=deadline:raise TimeoutError('source preparation active deadline expired')

def publish(path,raw,mode=0o600):
 assert path.parent.resolve(strict=True)==path.parent
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb') as stream:stream.write(raw)
 os.chmod(path,mode)
 assert take(path)[0]==raw

def save_json(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
 publish(path,raw)
 return pin(raw)

def rows_from_git(raw):
 rows={}
 for piece in raw.split(b'\0'):
  if not piece:continue
  header,name=piece.split(b'\t',1);mode,kind,oid=header.split()
  name=name.decode('utf-8')
  assert kind==b'blob' and mode in (b'100644',b'100755') and name not in rows
  rows[name]={'mode':mode.decode(),'git_blob':oid.decode()}
 return rows

def stage_rows(raw):
 rows={}
 for piece in raw.split(b'\0'):
  if not piece:continue
  header,name=piece.split(b'\t',1);mode,oid,stage=header.split()
  name=name.decode('utf-8')
  assert stage==b'0' and mode in (b'100644',b'100755') and name not in rows
  rows[name]={'mode':mode.decode(),'git_blob':oid.decode()}
 return rows

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--self-sha256',required=True)
 args=parser.parse_args()
 assert hex_id(args.self_sha256,64) and sys.version_info[:3]==(3,12,14)
 os.umask(0o022)
 assert OUT.parent.resolve(strict=True)==OUT.parent and not OUT.exists() and not OUT.is_symlink()
 OUT.mkdir(mode=0o700);(OUT/'logs').mkdir(mode=0o700)
 started=time.monotonic();deadline=started+QUALIFICATION_SECONDS
 report={'schema':'hepta.audit.runtime-typed-v3-rust-overlay-preparation.v1','status':'RUNNING',
  'scope':'source-only independent four-file overlay; HEAD is the retained base, not a new clean candidate',
  'base_head':BASE_HEAD,'base_tree':BASE_TREE,'source':str(REPO),
  'qualification_budget_seconds':QUALIFICATION_SECONDS,'failed_evidence_seconds':FAILED_EVIDENCE_SECONDS,
  'commands':[],'new_commit_created':False,'refs_published':False,
  'native_source_profile_complete':False,'original600_qualified':False,
  'original_release_qualified':False,'external_mcp_qualified':False,'native_or_rust_executed':False,
  'future_Hepta_tuple_written':False,'production_activated':False}
 inputs={};owner=None;run_owned=None;expected=None;old_capture=None;new_capture=None;new_dirs=None;failure=None
 env=dict(os.environ)
 for key in tuple(env):
  if key.startswith(('GIT_','PYTHON')) or key in ('LD_PRELOAD','BASH_ENV','ENV','CDPATH'):env.pop(key,None)
 env.update(PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',
  GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_ATTR_NOSYSTEM='1',LANG='C',LC_ALL='C')

 def read_input(path,expected_pin=None):
  check_time(deadline);raw,physical=take(path)
  assert not (stat.S_IMODE(physical[3]) & 0o022),str(path)
  if expected_pin:assert (len(raw),pin(raw)['sha256'])==expected_pin,str(path)
  inputs[str(path)]={'pin':pin(raw),'physical':physical}
  return raw

 def command(label,argv,cwd=REPO,cap=None):
  check_time(deadline)
  row={'label':label,'argv':argv,'cwd':str(cwd),'started':time.monotonic()-started}
  report['commands'].append(row)
  stdout=OUT/'logs'/(label+'.stdout');stderr=OUT/'logs'/(label+'.stderr')
  try:
   with stdout.open('xb') as a,stderr.open('xb') as b:
    os.chmod(stdout,0o600);os.chmod(stderr,0o600)
    run_owned(owner,argv,cwd=cwd,env=env,stdout=a,stderr=b,
     deadline=min(deadline,time.monotonic()+cap) if cap else deadline,row=row)
   owner_complete(row['process_ownership'])
  finally:
   row['elapsed_seconds']=time.monotonic()-started-row['started']
   for key,path in (('stdout',stdout),('stderr',stderr)):
    if path.exists():
     raw,physical=take(path);row[key]={'path':str(path),**pin(raw),'physical':physical}
  return take(stdout)[0]

 def git(label,*args,cwd=REPO):
  return command(label,['/usr/bin/git','-C',str(cwd),*args],cwd=cwd)

 try:
  self_raw=read_input(Path(__file__).resolve())
  assert pin(self_raw)['sha256']==args.self_sha256
  owner_raw=read_input(OWNER,PINS['owner'])
  ns={'__name__':'runtime_typed_contract_source_owner','__file__':str(OWNER)}
  exec(compile(owner_raw,str(OWNER),'exec',dont_inherit=True),ns)
  owner=ns['WorkflowProcessOwner']();run_owned=ns['run_owned_workflow_step']
  old_report=parse(read_input(OLD_REPORT,PINS['old_report']))
  assert old_report['status']=='READY_PRIVATE_FINAL_RUNTIME_SOURCE'
  assert (old_report['commit'],old_report['tree'],old_report['parents'])==(BASE_HEAD,BASE_TREE,BASE_PARENTS)
  assert old_report['terminal_complete_successor_source_unchanged'] is True
  owner_complete(old_report['process_cleanup_before_source_reread'])
  owner_complete(old_report['terminal_process_ownership'])
  expected=parse(read_input(OLD_MAP,PINS['old_map']))
  assert type(expected) is dict and len(expected)==30976 and sum(r['bytes'] for r in expected.values())==1222398886
  for name,row in expected.items():
   assert set(row)=={'bytes','sha256','git_blob','mode','physical'} and row['mode'] in ('100644','100755')
   rel=Path(name);assert rel.as_posix()==name and not rel.is_absolute() and all(p not in ('','.','..','.git') for p in rel.parts)
  assert tree_identity({n:{**r,'git_mode':r['mode']} for n,r in expected.items()})==BASE_TREE
  payload={name:read_input(BASE/('runtime-mcp-typed-v3-bridge-v1-'+suffix),(size,sha))
   for name,(suffix,size,sha) in PAYLOADS.items()}
  read_input(Path(sys.executable).resolve(strict=True))
  read_input(Path('/usr/bin/git').resolve(strict=True))
  read_input(OLD/'.git/HEAD')
  read_input(OLD/'.git/index')
  read_input(OLD/'.git/config')
  report['python']={'executable':sys.executable,'resolved':str(Path(sys.executable).resolve()),'version':sys.version}
  for store,sha in STORES:
   assert store.resolve(strict=True)==store and store.is_dir()
   entry=store/'info/alternates'
   if sha:assert pin(read_input(entry))['sha256']==sha
   else:assert not entry.exists() and not entry.is_symlink()
  old_capture,old_dirs=capture(OLD,expected,True);check_time(deadline)
  report['old_source_before']=save_json(OUT/'OLD-SOURCE-BEFORE.json',old_capture)
  raw=git('old-raw-commit','cat-file','commit',BASE_HEAD,cwd=OLD)
  assert commit_identity(raw)=={'commit':BASE_HEAD,'tree':BASE_TREE,'parents':BASE_PARENTS}
  assert pin(raw)=={'bytes':659,'sha256':'104ca855951035031c1eb1034f35f061eb96f10ee87c388604a517aaf8bf65d7'}
  publish(OUT/'BASE-COMMIT.raw',raw)
  old_head=git('old-head','rev-parse','HEAD',cwd=OLD).strip().decode();assert old_head==BASE_HEAD
  old_tree=git('old-complete-tree','ls-tree','-rz','--full-tree',BASE_HEAD,cwd=OLD)
  old_index=git('old-complete-index','ls-files','--stage','-z',cwd=OLD)
  logical={n:{k:r[k] for k in ('mode','git_blob')} for n,r in expected.items()}
  assert rows_from_git(old_tree)==stage_rows(old_index)==logical
  assert git('old-nonshallow','rev-parse','--is-shallow-repository',cwd=OLD)==b'false\n'
  REPO.mkdir(mode=0o700)
  git('initialize-private-repository','init','--quiet','.')
  git('disable-private-hooks','config','core.hooksPath','/dev/null')
  alternatives=''.join(str(store)+'\n' for store,_ in reversed(STORES)).encode()
  publish(REPO/'.git/objects/info/alternates',alternatives)
  git('checkout-exact-base','checkout','--detach',BASE_HEAD)
  fresh,fresh_dirs=capture(REPO,expected,False);check_time(deadline)
  assert {(r['physical'][0],r['physical'][1]) for r in fresh.values()}.isdisjoint(
   {(r['physical'][0],r['physical'][1]) for r in old_capture.values()})
  overlay={n:dict(r) for n,r in expected.items()}
  for name,raw in payload.items():
   path=REPO/name;before,physical=take(path)
   assert pin(before)=={k:expected[name][k] for k in ('bytes','sha256')}
   fd=os.open(path,os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW)
   with os.fdopen(fd,'wb') as stream:stream.write(raw)
   path.chmod(0o644)
   overlay[name]={**pin(raw),'git_blob':object_id('blob',raw),'mode':'100644'}
  git('stage-only-four-files','add','--',*sorted(PAYLOADS))
  overlay_tree=git('write-overlay-tree','write-tree').strip().decode()
  assert overlay_tree==tree_identity({n:{**r,'git_mode':r['mode']} for n,r in overlay.items()})
  changed=git('four-file-index-domain','diff','--cached','--name-only','-z',BASE_HEAD).split(b'\0')
  assert sorted(x.decode() for x in changed if x)==sorted(PAYLOADS)
  new_capture,new_dirs=capture(REPO,overlay,False);check_time(deadline)
  assert len(new_capture)==30976 and sum(r['bytes'] for r in new_capture.values())==1222403170
  report.update(overlay_tree=overlay_tree,source_files=len(new_capture),source_bytes=sum(r['bytes'] for r in new_capture.values()),
   source_inputs=save_json(OUT/'SOURCE-INPUTS.json',new_capture),
   four_file_delta={n:{'before':{k:expected[n][k] for k in ('bytes','sha256','git_blob','mode')},
    'after':{k:new_capture[n][k] for k in ('bytes','sha256','git_blob','mode')}} for n in sorted(PAYLOADS)},
   complete_original_domain_retained=True,old_new_file_inode_sets_disjoint=True,
   new_overlay_not_a_clean_commit=True)
  assert git('new-base-head','rev-parse','HEAD').strip().decode()==BASE_HEAD
  assert stage_rows(git('new-complete-index','ls-files','--stage','-z'))=={
   n:{k:r[k] for k in ('mode','git_blob')} for n,r in new_capture.items()}
  for name in ('HEAD','index','config','objects/info/alternates'):
   read_input(REPO/'.git'/name)
 except BaseException as error:
  failure=error;report['failure']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
 finally:
  terminal_end=deadline if failure is None else min(time.monotonic()+FAILED_EVIDENCE_SECONDS,started+QUALIFICATION_SECONDS+FAILED_EVIDENCE_SECONDS)
  try:
   if owner is not None:
    report['cleanup_before_source_readback']=owner.finish()
    owner_complete(report['cleanup_before_source_readback'])
   check_time(terminal_end)
   if expected is not None and old_capture is not None:
    observed,dirs=capture(OLD,expected,True)
    assert observed==old_capture and dirs==old_dirs
    report['old_source_after']=save_json(OUT/'OLD-SOURCE-AFTER.json',observed)
    report['old_source_full_physical_unchanged']=True
   if new_capture is not None:
    observed,dirs=capture(REPO,new_capture,True)
    assert observed==new_capture and dirs==new_dirs
    report['source_inputs_after']=save_json(OUT/'SOURCE-INPUTS-AFTER.json',observed)
    report['new_source_full_physical_unchanged']=True
   terminal={}
   for path,before in inputs.items():
    raw,physical=take(Path(path));after={'pin':pin(raw),'physical':physical}
    assert after==before,path;terminal[path]=after
   report['inputs_before']=inputs;report['inputs_after']=terminal
   for store,sha in STORES:
    if sha is None:assert not (store/'info/alternates').exists() and not (store/'info/alternates').is_symlink()
   check_time(terminal_end)
  except BaseException as error:
   report['terminal_failure']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
   failure=failure or error
  finally:
   if owner is not None:
    report['terminal_process_ownership']=owner.finish()
    try:owner_complete(report['terminal_process_ownership'])
    except BaseException as error:
     report['terminal_owner_failure']=str(error);failure=failure or error
  if failure is None:
   try:check_time(deadline)
   except BaseException as error:failure=error;report['deadline_failure']=str(error)
  report['status']='READY_RUST_CONTRACT_OVERLAY_ONLY' if failure is None else 'FAILED'
  report['wall_seconds']=time.monotonic()-started
  save_json(OUT/'RESULT.json',report)
 print(json.dumps({'status':report['status'],'result':str(OUT/'RESULT.json'),'wall_seconds':report['wall_seconds']},sort_keys=True))
 return 0 if failure is None else 1

if __name__=='__main__':
 raise SystemExit(main())
