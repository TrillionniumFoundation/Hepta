"""Prepare a detached ce965 candidate and fresh public tools; no project tests."""
import ast,hashlib,json,os,platform,re,shutil,stat,subprocess,sys,time,traceback
from pathlib import Path
W=Path(os.environ['GITHUB_WORKSPACE']).resolve(strict=True)
H=W/'.github/hia-module-aarch64-component'
OUT=Path(sys.argv[1]);OUT.mkdir(mode=0o700)
ROOT=OUT/'Core';META=OUT/'preparation';META.mkdir(mode=0o700)
SITE=Path(sys.argv[2]).resolve(strict=True)
BASE='ce965488cf4d488f1055b58a5b2d798c8974ae67'
TREE='3a928ec0db4214e8f7506d5916fd3d08f493bb8f'
PARENT='cb070fe4d5fed9b4ec656c4754e8cda8b48a0d27'
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp(s):return {k:getattr(s,k) for k in FIELDS}
def read(p):
 p=Path(p);assert p.resolve(strict=True)==p
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid in (0,os.geteuid()) and not s.st_mode&0o022
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(s.st_size+1)
  assert len(b)==s.st_size and stamp(s)==stamp(os.fstat(fd))==stamp(p.stat())
 finally:os.close(fd)
 return b,{'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(s)}
def pin(p):return read(p)[1]
def put(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 rb,ref=read(p);assert rb==b
 return ref
def snap(root,skip_git=False):
 result={}
 for p in sorted(root.rglob('*')):
  name=p.relative_to(root)
  if skip_git and '.git' in name.parts:continue
  if p.is_file() or p.is_symlink():result[name.as_posix()]=pin(p)
 return result
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
commands=[];held={};tools={};aliases={}
report={'schema':'hepta.audit.module-aarch64-public-preparation.v1','status':'STARTED','base':BASE,'tree':TREE,'project_executions':0,'native_executions':0,'qualification_inherited':False,'closure':[],'commands':commands}
def hold(p):
 b,r=read(p);held[str(p)]=r;return b
def run(label,args,cwd=W,allowed=(0,),seconds=120):
 started=time.monotonic()
 p=subprocess.run(args,cwd=cwd,capture_output=True,timeout=seconds,check=False)
 row={'label':label,'argv':args,'cwd':str(cwd),'returncode':p.returncode,'seconds':time.monotonic()-started,'stdout':put(META/'commands'/(label+'.stdout'),p.stdout),'stderr':put(META/'commands'/(label+'.stderr'),p.stderr)}
 commands.append(row);assert p.returncode in allowed,row
 return p
try:
 assert platform.system()=='Linux' and platform.machine()=='x86_64'
 assert sys.version_info[:3]==(3,14,10),sys.version
 assert os.environ['HOME']==str(Path(os.environ['HOME']).resolve(strict=True))
 manifest=json.loads(hold(H/'PAYLOAD_MANIFEST.json'))
 stages=json.loads(hold(H/'STAGES.json'))
 relation=json.loads(hold(H/'ENVIRONMENT_RELATION.json'))
 harness_manifest=json.loads(hold(H/'HARNESS_MANIFEST.json'))
 for name,expected in harness_manifest.items():
  raw=hold(H/name);assert {'bytes':len(raw),'sha256':sha(raw)}==expected
 for name in ('prepare.py','outer.py','child.py','execute.py','finish.py'):ast.parse(hold(H/name))
 original_outer=hold(H/'original/OUTER.py').decode()
 outer=hold(H/'outer.py').decode()
 original_child=hold(H/'original/CHILD.py').decode()
 child=hold(H/'child.py').decode()
 reversed_outer=outer
 for edit in reversed(relation['outer_edits']):
  assert reversed_outer.count(edit['new'])==1
  reversed_outer=reversed_outer.replace(edit['new'],edit['old'])
 assert reversed_outer==original_outer
 reversed_child=child
 for edit in reversed(relation['child_edits']):
  assert reversed_child.count(edit['new'])==1
  reversed_child=reversed_child.replace(edit['new'],edit['old'])
 assert reversed_child==original_child
 def finalbody(src):
  tree=ast.parse(src);return ast.dump(next(x for x in tree.body if isinstance(x,ast.Try)).finalbody and ast.Module(body=next(x for x in tree.body if isinstance(x,ast.Try)).finalbody,type_ignores=[]),include_attributes=False)
 assert finalbody(original_outer)==finalbody(outer)
 assert len(manifest)==10 and len(stages)==4
 for role,n in zip(stages,('native-modules','source-registry','aarch64-source','native-positions')):
  assert role['label']==n and role['component_owner_seconds']==180 and role['cleanup_seconds']==3
  assert role['tests'][:len(role['original_suites'])]==role['original_suites']
 assert sum(x['new_methods'] for x in stages)==20
 validation_sha=os.environ['GITHUB_SHA']
 branch_commit=run('validation-commit',['git','cat-file','commit',validation_sha]).stdout
 headers=branch_commit.split(b'\n\n',1)[0].splitlines()
 assert [x for x in headers if x.startswith(b'parent ')]==[('parent '+BASE).encode()]
 assert hashlib.sha1(b'commit '+str(len(branch_commit)).encode()+b'\0'+branch_commit).hexdigest()==validation_sha
 report['validation_commit']=put(META/'VALIDATION_COMMIT.bin',branch_commit)
 for edit in relation['temporary_push_exclusions']:
  raw=hold(W/edit['path']);assert {'bytes':len(raw),'sha256':sha(raw)}==edit['after']
  text=raw.decode();assert text.count(edit['new'])==1
  recovered=text.replace(edit['new'],edit['old']).encode()
  assert {'bytes':len(recovered),'sha256':sha(recovered)}==edit['before']
  assert text[text.index('\njobs:'):]==recovered.decode()[recovered.decode().index('\njobs:'):]
  if edit['path']!='.github/workflows/hia-core.yml':
   original=run('trigger-'+Path(edit['path']).stem,['git','show',BASE+':'+edit['path']]).stdout
   assert recovered==original
 run('clone',['git','clone','--no-local','--no-hardlinks','--no-checkout','--no-tags',str(W),str(ROOT)])
 run('checkout',['git','-c','core.autocrlf=false','checkout','--detach',BASE],cwd=ROOT)
 commit=run('base-commit',['git','cat-file','commit',BASE],cwd=ROOT).stdout
 assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==BASE
 header=commit.split(b'\n\n',1)[0].splitlines()
 assert [x for x in header if x.startswith(b'tree ')]==[('tree '+TREE).encode()]
 assert [x for x in header if x.startswith(b'parent ')]==[('parent '+PARENT).encode()]
 raw_ref=put(META/'RAW_BASE_COMMIT.bin',commit)
 tree_raw=run('base-tree',['git','ls-tree','-r','-l','-z',BASE],cwd=ROOT).stdout
 entries={}
 for record in tree_raw.split(b'\0'):
  if not record:continue
  left,name=record.split(b'\t',1);mode,kind,oid,size=left.split()
  name=name.decode();p=Path(name)
  assert kind==b'blob' and mode in (b'100644',b'100755') and not p.is_absolute() and '..' not in p.parts and '.git' not in p.parts and name not in entries
  entries[name]={'mode':mode.decode(),'git_blob':oid.decode(),'bytes':int(size)}
 assert len(entries)==7197 and sum(x['bytes'] for x in entries.values())==293295818
 before=snap(ROOT,True);assert set(before)==set(entries)
 for name,row in entries.items():
  raw,p=read(ROOT/name);assert len(raw)==row['bytes'] and blob(raw)==row['git_blob']
  assert bool(p['native9']['st_mode']&0o111)==(row['mode']=='100755')
 report['base_source']=put(META/'BASE_SOURCE.json',wire(before))
 base_git=snap(ROOT/'.git');report['base_git']=put(META/'BASE_GIT.json',wire(base_git))
 original_workflow=put(META/'ORIGINAL_WORKFLOW.yml',read(ROOT/'.github/workflows/hia-core.yml')[0])
 original_gate=put(META/'ORIGINAL_UNITTEST_GATE.py',read(ROOT/'tools/run_hia_unittest_gate.py')[0])
 applied=[]
 trigger_by_path={e['path']:e for e in relation['temporary_push_exclusions']}
 for row in manifest:
  name=row['path'];p=ROOT/name;old=read(p)[1] if p.exists() else None
  if row['before'] is None:assert old is None and name not in entries
  else:assert {'bytes':old['bytes'],'sha256':old['sha256']}==row['before']
  raw=hold(W/name)
  if name in trigger_by_path:
   edit=trigger_by_path[name];text=raw.decode();assert text.count(edit['new'])==1;raw=text.replace(edit['new'],edit['old']).encode()
  assert {'bytes':len(raw),'sha256':sha(raw)}==row['after']
  if old is not None:
   fd=os.open(p,os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW)
   with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  else:put(p,raw)
  actual,new=read(p);assert actual==raw
  applied.append({'path':name,'before':old,'after':new})
 after=snap(ROOT,True)
 assert len(after)==7198 and sum(x['bytes'] for x in after.values())==293337870
 assert set(after)-set(before)=={'tests/test_hia_module_aarch64.py'}
 assert {x for x in before if before[x]!=after[x]}=={x['path'] for x in manifest if x['before'] is not None}
 assert snap(ROOT/'.git')==base_git
 rows=[{'path':name,**{k:v for k,v in p.items() if k!='path'},'git_blob':blob(read(ROOT/name)[0])} for name,p in sorted(after.items())]
 row_ref=put(META/'CANDIDATE_SOURCE_ROWS.json',wire(rows))
 manifest_ref=put(META/'APPLIED_MANIFEST.json',wire(applied))
 git_ref=put(META/'CANDIDATE_GIT_ROWS.json',wire(base_git))
 assert read(ROOT/'tools/hia_selfhost_process_owner.py')[1]['sha256']=='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea'
 transport_path=Path(sys.argv[4]).resolve(strict=True)
 transport=json.loads(hold(transport_path))
 assert transport['schema']=='hepta.audit.public-python-private-transport.v2' and transport['status']=='PASS_PRIVATE_PYTHON_RELOCATION' and transport['closure']==[]
 assert transport['source_mutations']==transport['project_executions']==0 and transport['public_permissions_changed'] is False and transport['public_source_qualification_transferred'] is False
 assert transport['elapsed_seconds']<=transport['metadata_whole_seconds']==180
 private_prefix=Path(transport['destination']).resolve(strict=True)
 assert Path(sys.executable).resolve(strict=True)==private_prefix/'bin/python3.14' and Path(sys.base_prefix)==private_prefix
 def held_reference(ref):
  raw=hold(Path(ref['path']));assert held[ref['path']]==ref;return raw
 python_files=json.loads(held_reference(transport['copied_files']))
 assert len(python_files)==transport['file_count'] and sum(v['bytes'] for v in python_files.values())==transport['bytes']
 assert snap(private_prefix)==python_files
 public_before=json.loads(held_reference(transport['source_before']))
 assert public_before==json.loads(held_reference(transport['source_after']))
 original_copies=json.loads(held_reference(transport['copied_before_relocation']))
 original_executable=held_reference(transport['original_private_executable'])
 relocation=json.loads(held_reference(transport['loader_relocation']))
 layout=relocation['layout'];derived=relocation['files']
 assert relocation['original']==transport['original_private_executable']
 assert set(original_copies)==set(python_files)=={n for n,r in public_before.items() if r['kind']=='file'}
 for name,reference in original_copies.items():
  assert reference['bytes']==public_before[name]['reference']['bytes'] and reference['sha256']==public_before[name]['reference']['sha256']
 assert layout['before_sha256']==sha(original_executable) and layout['bytes']==len(original_executable)
 assert layout['before_text']==transport['source']+'/lib' and layout['after_text']=='$ORIGIN/../lib'
 assert layout['dynamic_tag'] in (15,29) and layout['complete_inverse_equal'] is True and layout['code_and_all_other_file_bytes_unchanged'] is True
 at=layout['offset'];size=layout['capacity_with_nul'];assert 0<=at and at+size<=len(original_executable)
 assert original_executable[at:at+size]==bytes.fromhex(layout['before_field_hex'])
 new_field=bytes.fromhex(layout['after_field_hex']);assert len(new_field)==size
 expected=original_executable[:at]+new_field+original_executable[at+size:]
 assert sha(expected)==layout['after_sha256']
 assert expected[:at]+original_executable[at:at+size]+expected[at+size:]==original_executable
 assert layout['changed_offsets']==[i for i,(a,b) in enumerate(zip(original_executable,expected)) if a!=b]
 expected_derived={n for n,r in original_copies.items() if r['bytes']==len(original_executable) and r['sha256']==sha(original_executable)}
 assert set(derived)==expected_derived and 'bin/python3.14' in derived
 for name in python_files:
  if name in derived:
   assert derived[name]=={'before':original_copies[name],'after':python_files[name]}
   assert read(private_prefix/name)[0]==expected
  else:assert python_files[name]==original_copies[name]
 assert transport['relocation_controls']['count']==22
 mapping_observations=json.loads(held_reference(transport['mapped_file_observations']))
 probe=json.loads(held_reference(transport['probe']['stdout']))
 assert set(mapping_observations)==set(transport['actual_loader_files'])==set(probe['mapped_files'])
 assert transport['mapped_file_refusals']=={}
 for name,row in mapping_observations.items():
  assert row['rejection_reasons']==[] and row['path']==row['resolved']==name
  assert row['lstat']==row['target_lstat']==transport['actual_loader_files'][name]['native9']
 assert transport['executable']==python_files['bin/python3.14']
 assert transport['probe']['returncode']==0
 held_reference(transport['probe']['stdout']);held_reference(transport['probe']['stderr'])
 for name,expected in python_files.items():
  actual=pin(private_prefix/name);assert actual==expected;tools[actual['path']]=actual
 for name,expected in transport['actual_loader_files'].items():
  actual=pin(Path(name));assert actual==expected and not Path(name).is_relative_to(Path(transport['source']));tools[name]=actual
 report['python_transport']=held[str(transport_path)]
 selected=[str(Path(sys.executable).resolve(strict=True)),'/usr/bin/ld','/usr/bin/as','/usr/bin/ld.lld-18','/usr/lib/llvm-18/bin/clang','/usr/bin/qemu-aarch64-static','/usr/bin/gcc','/usr/bin/cc','/usr/bin/objcopy','/usr/bin/readelf','/usr/bin/nm']
 resolved=set()
 for i,name in enumerate(selected):
  p=Path(name);real=p.resolve(strict=True);resolved.add(str(real))
  aliases[name]={'native9':stamp(p.lstat()),'resolved':str(real),'link':os.readlink(p) if p.is_symlink() else None}
  version=run('tool-version-%02d'%i,[name,'--version'],seconds=20)
  if name=='/usr/lib/llvm-18/bin/clang':assert b'clang version 18.' in version.stdout
  if name=='/usr/bin/ld.lld-18':assert b'LLD 18.' in version.stdout
  libraries=run('tool-ldd-%02d'%i,['/usr/bin/ldd',str(real)],allowed=(0,1),seconds=20)
  for line in (libraries.stdout+libraries.stderr).decode().splitlines():
   line=line.strip()
   if not line or line.startswith('linux-vdso.so.') or line in ('statically linked','not a dynamic executable'):continue
   m=re.fullmatch(r'(?:\S+\s+=>\s+)?(/\S+)\s+\(0x[0-9a-fA-F]+\)',line)
   assert m,('unrecognized loader mapping',line)
   resolved.add(str(Path(m.group(1)).resolve(strict=True)))
 tool_physical={}
 for name in sorted(resolved):
  p=Path(name);s=p.lstat()
  tool_physical[name]={'native9':stamp(s),'euid':os.geteuid(),'canonical':p.resolve(strict=True)==p,'regular':stat.S_ISREG(s.st_mode),'single_link':s.st_nlink==1,'owner_admitted':s.st_uid in (0,os.geteuid()),'group_other_write_clear':not bool(s.st_mode&0o022)}
 report['tool_physical_observation']=put(META/'TOOL_PHYSICAL_OBSERVATION.json',wire(tool_physical))
 print('HIA_PUBLIC_TOOL_PHYSICAL '+json.dumps(tool_physical,sort_keys=True),flush=True)
 for name in sorted(resolved):
  try:
   actual=pin(Path(name))
   assert name not in tools or tools[name]==actual
   tools[name]=actual
  except BaseException:
   report['tool_boundary_failure']={'path':name,**tool_physical[name]}
   print('HIA_PUBLIC_TOOL_REFUSAL '+json.dumps(report['tool_boundary_failure'],sort_keys=True),flush=True)
   raise
 sys.path.insert(0,str(SITE));import importlib.metadata
 versions={n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}
 assert versions=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0'}
 site_files=snap(SITE);assert site_files and not any('__pycache__' in Path(n).parts for n in site_files)
 site_ref=put(META/'PRIVATE_SITE_FILES.json',wire(site_files))
 pip_report_path=Path(sys.argv[3]).resolve(strict=True)
 pip_ref=put(META/'PIP_REPORT.json',read(pip_report_path)[0])
 pip=json.loads(read(pip_report_path)[0]);assert pip['install']
 for package in pip['install']:
  hashes=package['download_info']['archive_info']['hashes'];assert re.fullmatch('[0-9a-f]{64}',hashes['sha256'])
 tooling={'status':'PASS_PRIVATE_TOOLS_INSTALLED','closure':[],'global_installation':False,'requested':versions,'tool_files':site_ref,'tool_file_count':len(site_files),'pip_report':pip_ref,'host':'github-ubuntu-24.04','versions_inherited':False}
 tool_ref=put(META/'TOOLING_REPORT.json',wire(tooling))
 base_report_ref=put(META/'BASE_REPORT.json',wire({'base':BASE,'tree':TREE,'raw_commit':raw_ref,'source':report['base_source'],'git':report['base_git']}))
 candidate={'status':'PREPARED_FULL_SOURCE_CANDIDATE','base':BASE,'tree':TREE,'closure':[],'project_executions':0,'native_executions':0,'qualification_inherited':False,'source_rows':row_ref,'manifest':manifest_ref,'git_rows':git_ref,'git_file_count':len(base_git),'tools':tools,'pinned':{'base_report':base_report_ref}}
 candidate_ref=put(META/'CANDIDATE_REPORT.json',wire(candidate))
 environment_ref=put(META/'ENVIRONMENT_PROJECTION.json',wire({**relation,'actual_host':'GitHub ubuntu-24.04 x86_64','actual_python':sys.version,'actual_tools':tools,'actual_aliases':aliases,'actual_site_count':len(site_files),'actual_git_count':len(base_git),'git_and_tools_freshly_admitted':True,'final_pair':None}))
 failure_refs={}
 for attempt in ('R1','R4'):
  raw=hold(H/'original'/('DESKTOP_'+attempt+'_REPORT.json'));doc=json.loads(raw);assert doc['status'].startswith('FAIL_') and doc['closure']==[]
  failure_refs[attempt]=put(META/('DESKTOP_'+attempt+'_REPORT.json'),raw)
 for name,ref in held.items():assert pin(Path(name))==ref
 for name,ref in tools.items():assert pin(Path(name))==ref
 assert snap(SITE)==site_files and snap(ROOT,True)==after and snap(ROOT/'.git')==base_git
 report['held_inputs']=held;report['tools']=tools;report['aliases']=aliases;report['candidate_report']=candidate_ref;report['tooling_report']=tool_ref;report['environment_projection']=environment_ref
 report['status']='PASS_PUBLIC_PREPARATION'
 preflight_ref=put(META/'REPORT.json',wire(report))
 cfg={'schema':'hepta.audit.module-aarch64-desktop-component-input.v1','base':BASE,'tree':TREE,'output':str(OUT/'component'),'source_root':str(ROOT),'site':str(SITE),'candidate_report':candidate_ref,'tooling_report':tool_ref,'child':child,'authored_paths':sorted(x['path'] for x in manifest),'official_generated_paths':['docs/HIA_LANGUAGE_REGISTRY.json','docs/HIA_MCP_SCHEMA_PROJECTION.json','docs/HIA_LANGUAGE_REGISTRY.md','docs/CURRENT.md','docs/HIA_SELFHOST_CORE_SUPPORT.json'],'candidate_bytes':293337870,'stages':stages,'workflow_origin':original_workflow,'unittest_gate_origin':original_gate,'r1_failure':failure_refs['R1'],'r4_failure':failure_refs['R4'],'environment_projection':environment_ref,'preparation_materials':[preflight_ref,*held.values()]}
 input_ref=put(OUT/'INPUT.json',wire(cfg));assert input_ref['bytes']<=1048576
 print(json.dumps({'status':report['status'],'input':input_ref,'candidate':candidate_ref,'project_executions':0},sort_keys=True))
except BaseException:
 report['status']='FAIL_PUBLIC_PREPARATION';report['error']=traceback.format_exc();report['held_inputs']=held
 if not (META/'REPORT.json').exists():put(META/'REPORT.json',wire(report))
 raise
