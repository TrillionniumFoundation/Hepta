import ast,hashlib,importlib.util,json,os,stat,sys,time,traceback
from pathlib import Path
began=time.monotonic();raw=sys.stdin.buffer.read(1048577)
assert len(raw)<=1048576
cfg=json.loads(raw)
OUT=Path(cfg['output']);OUT.mkdir(mode=0o700)
ROOT=Path(cfg['source_root']);SITE=Path(cfg['site'])
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def stamp(s):return {k:getattr(s,k) for k in FIELDS}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 p=Path(p);assert p.resolve(strict=True)==p
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd)
  assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid in (0,os.geteuid()) and not a.st_mode&0o022
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  assert len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd)) and stamp(a)==stamp(p.stat())
 finally:os.close(fd)
 return b,{'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(a)}
def pin(p):return read(p)[1]
def put(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 rb,ref=read(p);assert rb==b
 return ref
def ref3(v):return {k:v[k] for k in ('path','bytes','sha256')}
held={}
def admitted(ref):
 b,p=read(Path(ref['path']));assert ref3(p)==ref3(ref)
 if 'native9' in ref:assert p['native9']==ref['native9']
 held[p['path']]=p
 return b
def snapshot(folder,exclude_git=False):
 result={}
 for p in sorted(folder.rglob('*')):
  rel=p.relative_to(folder)
  if exclude_git and '.git' in rel.parts:continue
  if p.is_file() or p.is_symlink():result[rel.as_posix()]=pin(p)
 return result
report={'schema':'hepta.audit.module-aarch64-desktop-component.v1','status':'STARTED','base':cfg['base'],
 'tree':cfg['tree'],'source_root':str(ROOT),'whole_seconds':570,'qualification_seconds':180,'cleanup_seconds':3,
 'claims':{'published_head_qualified':False,'cold_qualified':False,'installed_MCP_target_changed':False,
 'native_runner_execution':False,'physical_device_execution':False,'backend_refinement_proved':False,
 'ai_tool_domain_inherited':False},'closure':[]}
source_before=None;git_before=None;tools_before={};site_before=None;aliases_before={}
try:
 report['input']=put(OUT/'INPUT.json',raw);report['driver']=put(OUT/'RUN.py',sys.argv[1].encode())
 child=cfg['child'].encode();ast.parse(child);report['child']=put(OUT/'CHILD.py',child)
 origin=json.loads(admitted(cfg['candidate_report']))
 assert origin['base']==cfg['base']=='ce965488cf4d488f1055b58a5b2d798c8974ae67'
 assert origin['tree']==cfg['tree']=='3a928ec0db4214e8f7506d5916fd3d08f493bb8f'
 assert origin['status']=='PREPARED_FULL_SOURCE_CANDIDATE' and origin['closure']==[]
 assert origin['project_executions']==origin['native_executions']==0 and origin['qualification_inherited'] is False
 rows=json.loads(admitted(origin['source_rows']))
 expected={}
 for row in rows:
  logical=row['path'];p=Path(logical)
  assert not p.is_absolute() and '..' not in p.parts and '.git' not in p.parts
  assert logical not in expected
  expected[logical]={'path':str(ROOT/p),**{k:v for k,v in row.items() if k not in ('path','git_blob')}}
 source_before=snapshot(ROOT,True)
 assert source_before==expected and len(source_before)==7198 and sum(v['bytes'] for v in source_before.values())==cfg['candidate_bytes']
 report['source_before']=put(OUT/'SOURCE_BEFORE.json',wire(source_before))
 for row in rows:
  b=read(ROOT/row['path'])[0]
  assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['git_blob']
 manifest=json.loads(admitted(origin['manifest']))
 assert len(manifest)==10 and {r['path'] for r in manifest}==set(cfg['authored_paths'])
 for row in manifest:assert source_before[row['path']]==row['after']
 base_report=json.loads(admitted(origin['pinned']['base_report']))
 commit=admitted(base_report['raw_commit'])
 assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==cfg['base']
 header=commit.split(b'\n\n',1)[0].splitlines()
 assert [x for x in header if x.startswith(b'tree ')]==[('tree '+cfg['tree']).encode()]
 assert [x for x in header if x.startswith(b'parent ')]==[b'parent cb070fe4d5fed9b4ec656c4754e8cda8b48a0d27']
 git_before=snapshot(ROOT/'.git');assert git_before==json.loads(admitted(origin['git_rows'])) and len(git_before)==origin['git_file_count']>0
 report['git_before']=put(OUT/'GIT_BEFORE.json',wire(git_before))
 for name,expected_tool in origin['tools'].items():
  tools_before[name]=pin(Path(name));assert tools_before[name]==expected_tool
 for name in ('/usr/bin/ld','/usr/bin/as','/usr/bin/ld.lld-18'):
  p=Path(name);resolved=p.resolve(strict=True)
  assert str(resolved) in tools_before
  aliases_before[name]={'native9':stamp(p.lstat()),'resolved':str(resolved),'link':os.readlink(p) if p.is_symlink() else None}
 tooling=json.loads(admitted(cfg['tooling_report']))
 assert tooling['status']=='PASS_PRIVATE_TOOLS_INSTALLED' and tooling['closure']==[] and tooling['global_installation'] is False
 assert tooling['requested']=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0'}
 site_before=snapshot(SITE);assert site_before==json.loads(admitted(tooling['tool_files'])) and len(site_before)==tooling['tool_file_count']>0
 admitted(tooling['pip_report'])
 report['tools_before']=put(OUT/'TOOLS_BEFORE.json',wire({'executables':tools_before,'aliases':aliases_before,'private_python_site':site_before}))
 owner_path=ROOT/'tools/hia_selfhost_process_owner.py'
 owner_raw,owner_pin=read(owner_path)
 assert owner_pin['bytes']==21476 and owner_pin['sha256']=='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea'
 spec=importlib.util.spec_from_file_location('module_a64_component_owner',owner_path)
 owner=importlib.util.module_from_spec(spec);sys.modules[spec.name]=owner;spec.loader.exec_module(owner)
 assert owner.QUALIFICATION_SECONDS==180
 tmp=OUT/'tmp';tmp.mkdir(mode=0o700)
 env={'HOME':os.environ['HOME'],'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8',
 'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1','PYTHONHASHSEED':'0',
 'PYTHONPATH':str(ROOT)+os.pathsep+str(SITE)}
 stage_records=[];report['stages']=stage_records
 workflow=admitted(cfg['workflow_origin']).decode()
 gate=admitted(cfg['unittest_gate_origin']).decode()
 assert 'timeout' not in gate and 'result.testsRun==expected' in gate.replace(' ','')
 report['budget_relation']={'workflow_steps_have_explicit_wallclock':False,'component_owner_seconds':180,
   'component_cleanup_seconds':3,'single_aggregate_whole_seconds':570,'R1_failure_retained':cfg['r1_failure']}
 failure=json.loads(admitted(cfg['r1_failure']))
 assert failure['status']=='FAIL_MODULE_AARCH64_DESKTOP_COMPONENT' and failure['closure']==[]
 r4=json.loads(admitted(cfg['r4_failure']));assert r4['status'].startswith('FAIL_') and r4['closure']==[]
 report['environment_projection']=json.loads(admitted(cfg['environment_projection']))
 for artifact in cfg['preparation_materials']:admitted(artifact)
 report['budget_relation']['R4_failure_retained']=cfg['r4_failure']
 all_ids=[];new_ids=[];stage_sources=[]
 for stage in cfg['stages']:
  label=stage['label'];assert label in ('native-modules','source-registry','aarch64-source','native-positions')
  start=workflow.index(stage['workflow_step']);end=workflow.find('\n      - name:',start+1)
  body=workflow[start:end if end>=0 else len(workflow)]
  assert body==stage['workflow_body']
  suite_line=next(line.strip() for line in body.splitlines() if 'python -B tools/run_hia_unittest_gate.py ' in line)
  suites=suite_line.split('python -B tools/run_hia_unittest_gate.py ',1)[1].split()
  assert suites==stage['original_suites']
  assert stage['tests'][:len(suites)]==suites
  assert stage['component_owner_seconds']==180 and stage['cleanup_seconds']==3 and stage['ci_step_wall_clock_seconds'] is None
  step=OUT/label;step.mkdir(mode=0o700);results=step/'results';results.mkdir(mode=0o700)
  argv=[sys.executable,'-B',str(OUT/'CHILD.py'),str(ROOT),str(results),str(SITE),json.dumps(stage,sort_keys=True)]
  record={'label':label,'workflow_step':stage['workflow_step'],'invocation':{'argv':argv,'cwd':str(ROOT),'env':env,'owner_implementation':owner_pin}}
  stage_records.append(record)
  assert time.monotonic()-began<387,'insufficient shared whole570 remainder for original180+3 owner'
  returned=owner.run_owned(argv,cwd=ROOT,env=env,stdout_path=step/'stdout.bin',stderr_path=step/'stderr.bin',
   receipt_path=step/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  record['owner']=returned;record['returned']=put(step/'RETURNED.json',wire(returned))
  owner_bytes,receipt_pin=read(step/'owner.json');receipt=json.loads(owner_bytes)
  request_bytes,request_pin=read(step/'owner.json.request.json')
  evidence={name:pin(step/filename) for name,filename in [('receipt','owner.json'),('request','owner.json.request.json'),('stdout','stdout.bin'),('stderr','stderr.bin'),('returned','RETURNED.json')]}
  record['owner_files']=evidence
  record['owner_relation']={
   'keys':set(returned)==set(receipt)|{'supervisor_returncode','receipt_sha256'},
   'raw_fields_equal':all(returned.get(k)==v for k,v in receipt.items()),
   'receipt_sha256':returned.get('receipt_sha256')==sha(owner_bytes),
   'request_sha256':returned.get('request_sha256')==sha(request_bytes)}
  assert all(record['owner_relation'].values()),'raw owner receipt/returned relation differs'
  result_path=results/'RESULT.json';result=None
  if result_path.exists():
   result_bytes,result_pin=read(result_path);result=json.loads(result_bytes);record['result']=result_pin
   record['result_summary']={k:result[k] for k in ('status','elapsed_seconds','closure')}
   if 'tests' in result:
    test_bytes,test_pin=read(Path(result['tests']['path']));assert ref3(test_pin)==result['tests']
    tests=json.loads(test_bytes)
    record['tests']={k:tests[k] for k in ('count','discovered','success','failures','errors','skipped')}
    discovery=json.loads(read(results/'DISCOVERY.json')[0])
    assert discovery['modules']==stage['tests'] and discovery['count']==len(discovery['methods'])
    all_ids.extend(discovery['methods']);new_ids.extend(x for x in discovery['methods'] if x.startswith('tests.test_hia_module_aarch64.'))
   record['qemu_cases']=result.get('qemu',{}).get('cases',[])
   if 'development_lowering' in result:
    fixture_bytes,fixture_pin=read(Path(result['development_lowering']['path']))
    assert ref3(fixture_pin)==result['development_lowering'];fixture=json.loads(fixture_bytes)
    assert fixture['scope']=='EXPLICIT_DEVELOPMENT_ONLY' and fixture['cold_qualification'] is False and fixture['unit_count']==33
    record['development_lowering']=fixture_pin
   if 'error' in result:record['child_error']=result['error']
  else:record['child_error']='stage did not publish RESULT.json'
  put(step/'STAGE_OBSERVATION.json',wire(record))
  assert returned['status']=='OWNED_PROCESS_COMPLETED' and returned['returncode']==0 and returned['supervisor_returncode']==0 and not returned['timed_out'],'actual stage process failed: '+label
  assert returned['qualification_seconds']==180 and returned['cleanup_seconds']==3
  assert returned['exit_observed_before_deadline'] is True and returned['cleanup']['complete'] is True and returned['cleanup']['observed_echild'] is True
  assert not returned['cleanup']['remaining_direct_children'] and not returned['cleanup']['errors'] and not returned['cleanup']['deadline_exceeded']
  assert result and result['status']=='PASS_MODULE_AARCH64_COMPONENT' and result['closure']==[]
  assert record['tests']['success'] and record['tests']['count']==record['tests']['discovered'] and not record['tests']['skipped']
  assert len(record['qemu_cases'])==(3 if stage['qemu'] else 0)
  first=json.loads(read(results/'SOURCE_BEFORE_TESTS.json')[0]);last=json.loads(read(results/'SOURCE_AFTER_TESTS.json')[0])
  assert first==last
  if stage_sources:assert first==stage_sources[0]
  stage_sources.append(first)
 assert len(stage_records)==4 and len(all_ids)==len(set(all_ids)) and len(new_ids)==len(set(new_ids))==20
 report['tests']={'count':len(all_ids),'new_count':len(new_ids),'success':True,'skipped':[]}
 report['discovery']=put(OUT/'ALL_DISCOVERY.json',wire({'methods':all_ids,'new_methods':new_ids}))
 report['status']='PASS_MODULE_AARCH64_DESKTOP_COMPONENT'
except BaseException:
 report['status']='FAIL_MODULE_AARCH64_DESKTOP_COMPONENT';report['error']=traceback.format_exc()
finally:
 if source_before is not None:
  try:
   after=snapshot(ROOT,True);report['source_after']=put(OUT/'SOURCE_AFTER.json',wire(after))
   allowed=set(cfg['official_generated_paths'])
   assert set(after)==set(source_before)
   changed={n for n in after if after[n]!=source_before[n]}
   report['generated_changed']=sorted(changed)
   report['generated_relations']={n:{'before':source_before[n],'after':after[n]} for n in sorted(changed)}
   if not changed<=allowed:report['closure'].append({'unexpected_source_changes':sorted(changed-allowed)})
   for n in cfg['authored_paths']:
    if after[n]!=source_before[n]:report['closure'].append({'authored_source_changed':n})
   report['stage_source_observations']={}
   for stage in cfg['stages']:
    folder=OUT/stage['label']/'results'
    observed={}
    for key in ('SOURCE_BEFORE_TESTS.json','SOURCE_AFTER_TESTS.json'):
     p=folder/key
     if p.exists():
      content,reference=read(p);observed[key]=reference
      if json.loads(content)!=after:report['closure'].append({'source_test_closure':stage['label'],'file':key})
    if observed:report['stage_source_observations'][stage['label']]=observed
  except BaseException as e:report['closure'].append({'source':repr(e)})
 if git_before is not None:
  try:
   after=snapshot(ROOT/'.git');report['git_after']=put(OUT/'GIT_AFTER.json',wire(after))
   if after!=git_before:report['closure'].append({'git':'changed'})
  except BaseException as e:report['closure'].append({'git':repr(e)})
 try:
  after_tools={p:pin(Path(p)) for p in tools_before}
  after_aliases={p:{'native9':stamp(Path(p).lstat()),'resolved':str(Path(p).resolve(strict=True)),'link':os.readlink(p) if Path(p).is_symlink() else None} for p in aliases_before}
  after_site=snapshot(SITE) if site_before is not None else None
  report['tools_after']=put(OUT/'TOOLS_AFTER.json',wire({'executables':after_tools,'aliases':after_aliases,'private_python_site':after_site}))
  if after_tools!=tools_before or after_aliases!=aliases_before or after_site!=site_before:report['closure'].append({'tools':'changed'})
 except BaseException as e:report['closure'].append({'tools':repr(e)})
 for name,before in held.items():
  try:
   if pin(Path(name))!=before:report['closure'].append({'input':name})
  except BaseException as e:report['closure'].append({'input':name,'error':repr(e)})
 report['held_inputs']=held;report['elapsed_seconds']=time.monotonic()-began
 if report['closure'] or report['elapsed_seconds']>570:report['status']='FAIL_MODULE_AARCH64_DESKTOP_CLOSURE'
 final_ref=put(OUT/'REPORT.json',wire(report));print(json.dumps(ref3(final_ref),sort_keys=True))
sys.exit(0 if report['status']=='PASS_MODULE_AARCH64_DESKTOP_COMPONENT' else 1)
