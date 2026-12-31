"""Prepare fixed57 with nine checked-exit leaves and three unchanged admitted traversal prerequisites."""
import ast,importlib.metadata,json,os,subprocess,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
BASE='57f980c0b889d24fc6235350b6d7b0fdf7f6a99c'
TREE='1c305c2af06c0e9c057631790dc94132f3fe6643'
PARENT='cb82dfc3ea38932236c27ca2534eda998b9b09fe'
W=Path(os.environ['GITHUB_WORKSPACE']).resolve(strict=True)
H=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]);OUT.mkdir(mode=0o700);META=OUT/'preparation';META.mkdir(mode=0o700)
SITE=Path(sys.argv[2]).resolve(strict=True);TRANSPORT=Path(sys.argv[3]).resolve(strict=True)
ROOT=OUT/'Core';BEGAN=time.monotonic()
report={'schema':'hepta.audit.checked-authoring-exit-preparation.v1','status':'STARTED',
 'base':BASE,'tree':TREE,'maintenance_executions':0,'project_tests':0,'native_qualification':False,
 'metadata_seconds':180,'closure':[],'commands':[]}
held={};public_source_after=None;source_before=None;git_before=None;tools={};aliases={}
def hold(p):
 raw,ref=read(p);held[str(p)]=ref;return raw
def execute(label,argv,seconds=30,cwd=W,env=None):
 started=time.monotonic_ns()
 r=subprocess.run(argv,cwd=cwd,env=env,capture_output=True,timeout=seconds,check=False)
 report['commands'].append({'label':label,'argv':argv,'started_ns':started,'ended_ns':time.monotonic_ns(),
  'returncode':r.returncode,'stdout':put(META/(label+'.stdout'),r.stdout),'stderr':put(META/(label+'.stderr'),r.stderr)})
 require(r.returncode==0,'metadata command failed: '+label)
 return r.stdout
def check_retained_ast(before,after,row):
 if row['path'].endswith('generate_hia_selfhost.py'):
  a=ast.parse(before);b=ast.parse(after)
  require(len(a.body)==len(b.body),'production top-level node domain')
  for left,right in zip(a.body,b.body,strict=True):
   if isinstance(left,ast.FunctionDef) and left.name=='compact_authoring_cfg':
    require(isinstance(right,ast.FunctionDef) and right.name==left.name,'production changed function')
   else:require(ast.dump(left,include_attributes=False)==ast.dump(right,include_attributes=False),
                'unrelated production AST changed')
 elif row['path']=='tests/test_hia_authoring_cfg.py':
  old_methods={(node.name,method.name):ast.dump(method,include_attributes=False)
   for node in ast.parse(before).body if isinstance(node,ast.ClassDef)
   for method in node.body if isinstance(method,ast.FunctionDef) and method.name.startswith('test_')}
  new_methods={(node.name,method.name):ast.dump(method,include_attributes=False)
   for node in ast.parse(after).body if isinstance(node,ast.ClassDef)
   for method in node.body if isinstance(method,ast.FunctionDef) and method.name.startswith('test_')}
  require(len(old_methods)==10 and len(new_methods)==28
          and all(new_methods.get(k)==v for k,v in old_methods.items()),'original test AST changed')
  retained=row['retained_component'];e=retained['from_base_edit'];offset=e['offset_utf8']
  prior=before[:offset]+e['replacement'].encode()+before[offset+len(e['old'].encode()):]
  require(source_pin(prior)==retained['pin'],'complete retained27 source pin')
  retained_methods={(node.name,method.name):ast.dump(method,include_attributes=False)
   for node in ast.parse(prior).body if isinstance(node,ast.ClassDef)
   for method in node.body if isinstance(method,ast.FunctionDef) and method.name.startswith('test_')}
  require(len(retained_methods)==19 and all(new_methods.get(k)==v for k,v in retained_methods.items()),
          'retained27 test AST changed')
 elif row['path'] in ('hepta/hia_program.py','tools/qualify_hia_mcp_author_closure.py'):
  a=ast.parse(before);b=ast.parse(after)
  require(len(a.body)==len(b.body),'traversal top-level node domain')
  changed_functions=set()
  for left,right in zip(a.body,b.body,strict=True):
   if ast.dump(left,include_attributes=False)!=ast.dump(right,include_attributes=False):
    require(isinstance(left,ast.FunctionDef) and isinstance(right,ast.FunctionDef)
            and left.name==right.name and left.name in row['allowed_functions'],
            'unrelated production AST changed')
    changed_functions.add(left.name)
  require(changed_functions==set(row['allowed_functions']),'precise changed production functions')
 else:
  require(row['path']=='tests/test_hia_structure_traversal.py','unexpected candidate test')
  old_methods={(node.name,method.name):ast.dump(method,include_attributes=False)
   for node in ast.parse(before).body if isinstance(node,ast.ClassDef)
   for method in node.body if isinstance(method,ast.FunctionDef) and method.name.startswith('test_')}
  new_methods={(node.name,method.name):ast.dump(method,include_attributes=False)
   for node in ast.parse(after).body if isinstance(node,ast.ClassDef)
   for method in node.body if isinstance(method,ast.FunctionDef) and method.name.startswith('test_')}
  require(len(old_methods)==10 and len(new_methods)==21
          and all(new_methods.get(k)==v for k,v in old_methods.items()),
          'original10 traversal controls or complete2400 corpus changed')

def check_new_exit_ast(before,after,path):
 a=ast.parse(before);b=ast.parse(after)
 if path=='tests/test_hia_authoring_cfg.py':
  original_methods={(n.name,m.name):ast.dump(m,include_attributes=False)
   for n in a.body if isinstance(n,ast.ClassDef)
   for m in n.body if isinstance(m,ast.FunctionDef) and m.name.startswith('test_')}
  new_methods={(n.name,m.name):ast.dump(m,include_attributes=False)
   for n in b.body if isinstance(n,ast.ClassDef)
   for m in n.body if isinstance(m,ast.FunctionDef) and m.name.startswith('test_')}
  require(len(original_methods)==28 and len(new_methods)==38
          and all(new_methods.get(k)==v for k,v in original_methods.items()),
          'complete original28 plus10 checked-exit methods')
  extras=[n for n in b.body if isinstance(n,ast.ClassDef) and n.name=='CheckedAuthoringExitTests']
  require(len(extras)==1 and ast.dump(ast.Module(body=[n for n in b.body if n is not extras[0]],
          type_ignores=[]),include_attributes=False)==ast.dump(a,include_attributes=False),
          'old complete authoring-test AST changed')
  return
 domains={
  'tools/generate_hia_selfhost.py':({'compact_authoring_cfg'},{'_compact_authoring_cfg_result','compact_authoring_cfg_checked'},None),
  'tools/generate_hia_core_lowering.py':({'document','write'},{'_authoring_document','checked_document'},'tools.generate_hia_selfhost'),
  'tools/generate_hia_machine_object.py':({'write'},set(),'tools.generate_hia_core_lowering'),
  'tools/generate_hia_agent_schema.py':({'_renumber_schema_values','document'},{'_renumber_schema_values_result','_document_result','checked_document'},'__main__'),
  'tools/generate_hia_mcp_service.py':({'document'},{'_authoring_document','checked_document'},'tools.generate_hia_selfhost'),
  'tools/generate_hia_mcp_job_bridge.py':({'document'},{'_authoring_document','checked_document'},'tools.generate_hia_selfhost'),
  'tools/generate_hia_mcp_request_audit.py':(set(),set(),'tools.generate_hia_mcp_service'),
  'tools/hia_mcp_author_closure.py':({'current_component_sources'},set(),None),
 }
 require(path in domains,'unexpected checked-exit source path')
 changed,added,nonfunction=domains[path]
 af={n.name:ast.dump(n,include_attributes=False) for n in a.body if isinstance(n,ast.FunctionDef)}
 bf={n.name:ast.dump(n,include_attributes=False) for n in b.body if isinstance(n,ast.FunctionDef)}
 require(set(bf)-set(af)==added and not set(af)-set(bf)
         and {name for name in af if af[name]!=bf[name]}==changed,
         'precise checked-exit function domain')
 an=[n for n in a.body if not isinstance(n,ast.FunctionDef)]
 bn=[n for n in b.body if not isinstance(n,ast.FunctionDef)]
 require(len(an)==len(bn),'unrelated top-level domain')
 differences=[]
 for left,right in zip(an,bn,strict=True):
  if ast.dump(left,include_attributes=False)==ast.dump(right,include_attributes=False):continue
  differences.append((left,right))
  if nonfunction=='__main__':
   require(isinstance(left,ast.If) and isinstance(right,ast.If)
           and ast.dump(left.test,include_attributes=False)==ast.dump(right.test,include_attributes=False),
           'schema command-line selection condition changed')
  else:
   require(nonfunction is not None and isinstance(left,ast.ImportFrom) and isinstance(right,ast.ImportFrom)
           and left.module==right.module==nonfunction,'unrelated import or top-level changed')
 require(len(differences)==(0 if nonfunction is None else 1),'precise import or CLI change count')

try:
 manifest=json.loads(hold(H/'MANIFEST.json'))
 for name,expected in manifest.items():
  raw=hold(H/name);require({'bytes':len(raw),'sha256':sha(raw)}==expected,'observer input pin')
  if name.endswith('.py'):ast.parse(raw)
 trigger_relation=json.loads(hold(H/'TRIGGER_EXACT_EDITS.json'))
 for edit in trigger_relation['edits']:
  raw=hold(W/edit['path']).decode();require(raw.count(edit['new'])==1,'one branch exclusion')
  reverted=raw.replace(edit['new'],edit['old']).encode()
  require({'bytes':len(reverted),'sha256':sha(reverted),'git_blob':hashlib.sha1(b'blob '+str(len(reverted)).encode()+b'\0'+reverted).hexdigest()}==edit['before'],'complete trigger inverse')
  require(raw[raw.index('\njobs:'):]==reverted.decode()[reverted.decode().index('\njobs:'):],'workflow jobs changed')
 pip=json.loads(hold(SITE.parent/'pip-report.json'))
 require(pip['install'] and all(len(row['download_info']['archive_info']['hashes']['sha256'])==64 for row in pip['install']),'complete pip archive identities')
 transport=json.loads(hold(TRANSPORT));require(transport['status']=='PASS_PRIVATE_PYTHON_RELOCATION' and transport['closure']==[],'private Python transport failed')
 prefix=Path(transport['destination']).resolve(strict=True)
 require(Path(sys.executable).resolve(strict=True)==prefix/'bin/python3.14' and Path(sys.base_prefix)==prefix,'actual private Python')
 original_tools=json.loads(admitted(transport['copied_files']))
 require(snapshot(prefix)==original_tools,'complete copied and derived prefix changed')
 pth=prefix/'lib/python3.14/site-packages/zz_hia_traversal_dependencies.pth'
 require(SITE.is_absolute() and os.pathsep not in str(SITE) and '\n' not in str(SITE),'dependency site path')
 route=put(pth,(str(SITE)+'\n').encode('ascii'),0o644)
 final_prefix=snapshot(prefix)
 require(set(final_prefix)==set(original_tools)|{pth.relative_to(prefix).as_posix()},'unexpected tool configuration domain')
 require(all(final_prefix[n]==r for n,r in original_tools.items()),'private executable or original tool file changed')
 report['dependency_route']={'added':route,'public_prefix_mutated':False,'before':transport['copied_files'],'final':put(META/'PYTHON_FINAL.json',wire(final_prefix))}
 site=snapshot(SITE);require(site and not any('__pycache__' in Path(n).parts for n in site),'private dependency files')
 clean={'HOME':os.environ['HOME'],'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8',
  'TZ':'UTC','TMPDIR':os.environ['TMPDIR'],'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0'}
 probe="import importlib.metadata,json,pathlib,sys,jsonschema,z3,ctypes,ssl,sqlite3,bz2,lzma,math; print(json.dumps({'executable':sys.executable,'versions':{n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')},'jsonschema':jsonschema.__file__,'z3':z3.__file__,'maps':sorted({x.split()[-1] for x in pathlib.Path('/proc/self/maps').read_text().splitlines() if x.split()[-1].startswith('/')})},sort_keys=True))"
 observed=json.loads(execute('tool-probe',[sys.executable,'-I','-B','-c',probe],20,env=clean))
 require(observed['versions']=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'original public dependency versions')
 require(Path(observed['jsonschema']).is_relative_to(SITE) and Path(observed['z3']).is_relative_to(SITE),'actual dependency origin')
 tools={ref['path']:ref for ref in final_prefix.values()}
 tools.update({ref['path']:ref for ref in site.values()})
 physical={}
 for name in sorted(observed['maps']):
  p=Path(name);s=p.lstat();resolved=p.resolve(strict=True);reasons=[]
  for ok,key in ((p==resolved,'canonical'),(stat.S_ISREG(s.st_mode),'regular'),(s.st_nlink==1,'single_link'),(s.st_uid in (0,os.geteuid()),'owner'),(not s.st_mode&0o022,'write_bits')):
   if not ok:reasons.append(key)
  if p.is_relative_to(Path(transport['source'])):reasons.append('original_public_prefix')
  physical[name]={'path':name,'resolved':str(resolved),'native9':stamp(s),'rejection_reasons':reasons}
 report['mapped_files']=put(META/'MAPPED_FILES.json',wire(physical))
 require(not any(r['rejection_reasons'] for r in physical.values()),'mapped tools refused')
 for name in physical:tools[name]=read(Path(name))[1]
 for name in ('/usr/bin/git','/usr/bin/as','/usr/bin/ld','/usr/bin/gcc','/usr/bin/objcopy','/usr/bin/readelf','/usr/bin/nm'):
  original=Path(name);p=original.resolve(strict=True);tools[str(p)]=read(p)[1]
  aliases[name]={'lstat':stamp(original.lstat()),'resolved':str(p),'link':os.readlink(original) if original.is_symlink() else None}
 report['tool_files']=put(META/'TOOLS.json',wire(tools))
 validation=execute('validation-commit',['git','cat-file','commit',os.environ['GITHUB_SHA']],30)
 require(hashlib.sha1(b'commit '+str(len(validation)).encode()+b'\0'+validation).hexdigest()==os.environ['GITHUB_SHA'],'validation commit')
 require([x for x in validation.split(b'\n\n',1)[0].splitlines() if x.startswith(b'parent ')]==[('parent '+BASE).encode()],'validation sole base')
 report['validation_commit']=put(META/'VALIDATION_COMMIT.bin',validation)
 source_creation_umask=os.umask(0o022)
 try:
  execute('clone',['git','clone','--no-local','--no-hardlinks','--no-checkout','--no-tags',str(W),str(ROOT)],120)
  execute('checkout',['git','-c','core.autocrlf=false','checkout','--detach',BASE],30,ROOT)
 finally:
  os.umask(source_creation_umask)
 report['source_creation']={'umask_during_new_checkout':0o022,'restored_umask':source_creation_umask,
  'existing_source_permissions_changed':False,'source_admission_after_creation':True}
 commit=execute('raw-commit',['git','cat-file','commit',BASE],30,ROOT)
 require(hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==BASE,'actual base commit')
 headers=commit.split(b'\n\n',1)[0].splitlines()
 require([x for x in headers if x.startswith(b'tree ')]==[('tree '+TREE).encode()] and [x for x in headers if x.startswith(b'parent ')]==[('parent '+PARENT).encode()],'base tree and sole parent')
 report['raw_commit']=put(META/'RAW_COMMIT.bin',commit)
 tree=execute('source-tree',['git','ls-tree','-r','-l','-z',BASE],30,ROOT);entries={}
 for entry in tree.split(b'\0'):
  if not entry:continue
  left,name=entry.split(b'\t',1);mode,kind,oid,size=left.split();name=name.decode('utf-8')
  require(kind==b'blob' and mode in (b'100644',b'100755') and name not in entries and not Path(name).is_absolute() and '..' not in Path(name).parts,'Git source row')
  entries[name]=(mode.decode(),oid.decode(),int(size))
 require(len(entries)==7197 and sum(v[2] for v in entries.values())==293360988,'full fixed57 source domain')
 source_before=snapshot(ROOT,True);require(set(source_before)==set(entries),'complete source names')
 for name,(mode,oid,size) in entries.items():
  raw,ref=read(ROOT/name)
  require(len(raw)==size and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid,'complete source blob')
  require(stat.S_IMODE(ref['native9']['st_mode'])=={'100644':0o644,'100755':0o755}[mode],'complete Git source mode')
 git_before=snapshot(ROOT/'.git')
 report['source_before']=put(META/'SOURCE_BEFORE.json',wire(source_before))
 report['git_before']=put(META/'GIT_BEFORE.json',wire(git_before))
 report['base_source_before']=report['source_before']
 patches=json.loads(hold(H/'CANDIDATE.json'))
 require(patches['schema']=='hepta.audit.checked-authoring-exit-joint-candidate.v1' and patches['base']==BASE,
         'candidate basis')
 require({row['path'] for row in patches['entries']}==
         {"tools/generate_hia_selfhost.py","tools/generate_hia_core_lowering.py","tools/generate_hia_machine_object.py","tools/generate_hia_agent_schema.py","tools/generate_hia_mcp_service.py","tools/generate_hia_mcp_job_bridge.py","tools/generate_hia_mcp_request_audit.py","tools/hia_mcp_author_closure.py","tests/test_hia_authoring_cfg.py","hepta/hia_program.py","tests/test_hia_structure_traversal.py","tools/qualify_hia_mcp_author_closure.py"} and len(patches['entries'])==12,
         'complete candidate leaf domain')
 base_source_before=source_before
 for row in patches['entries']:
  path=ROOT/row['path'];before,before_ref=read(path);after=hold(W/row['path'])
  def source_pin(raw):
   return {'bytes':len(raw),'sha256':sha(raw),
           'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
  require(source_pin(before)==row['before'] and source_pin(after)==row['after'],'candidate complete pins')
  reconstructed=before
  for edit in row['edits']:
   offset=edit['offset_utf8'];old=edit['old'].encode();new=edit['replacement'].encode()
   require(reconstructed[offset:offset+len(old)]==old,'complete candidate old span')
   reconstructed=reconstructed[:offset]+new+reconstructed[offset+len(old):]
  require(reconstructed==after,'complete candidate forward')
  for edit in reversed(row['edits']):
   offset=edit['offset_utf8'];old=edit['old'].encode();new=edit['replacement'].encode()
   require(reconstructed[offset:offset+len(new)]==new,'complete candidate new span')
   reconstructed=reconstructed[:offset]+old+reconstructed[offset+len(new):]
  require(reconstructed==before,'complete candidate inverse')
  checkpoint=before
  retained=row['retained_projection'];new_exit=row['checked_exit_projection']
  require(row['edits']==((retained['edits'] if retained is not None else [])
          +(new_exit['edits'] if new_exit is not None else [])),'complete composed edit domain')
  if retained is not None:
   require(retained['path']==row['path'] and retained['before']==row['before'],'retained prerequisite basis')
   for edit in retained['edits']:
    offset=edit['offset_utf8'];prior=edit['old'].encode();replacement=edit['replacement'].encode()
    require(checkpoint[offset:offset+len(prior)]==prior,'retained actual old span')
    checkpoint=checkpoint[:offset]+replacement+checkpoint[offset+len(prior):]
   require(source_pin(checkpoint)==retained['after'],'retained complete source checkpoint')
   check_retained_ast(before,checkpoint,retained)
  if new_exit is not None:
   require(source_pin(checkpoint)==new_exit['before'],'checked-exit actual source checkpoint')
   check_new_exit_ast(checkpoint,after,row['path'])
  else:
   require(checkpoint==after,'unchanged prerequisite source differs')
  fd=os.open(path,os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW)
  with os.fdopen(fd,'wb') as f:
   current=os.fstat(f.fileno())
   require(current.st_dev==before_ref['native9']['st_dev'] and current.st_ino==before_ref['native9']['st_ino']
           and current.st_nlink==1,'candidate output inode changed')
   f.write(after);f.flush();os.fsync(f.fileno())
  final,final_ref=read(path);require(final==after and stat.S_IMODE(final_ref['native9']['st_mode'])==0o644,
                                  'candidate full write/mode')
 source_before=snapshot(ROOT,True)
 require(set(source_before)==set(base_source_before),'candidate full source name domain')
 changed={row['path'] for row in patches['entries']}
 require(all(source_before[name]==ref for name,ref in base_source_before.items() if name not in changed),
         'unrelated source mutation')
 require(sum(ref['bytes'] for ref in source_before.values())==293417836
         and patches['delta_bytes']==56848,'candidate full byte total')
 require(snapshot(ROOT/'.git')==git_before,'candidate Git changed')
 report['source_before']=put(META/'CANDIDATE_SOURCE_BEFORE.json',wire(source_before))
 report['candidate']=patches
 report['candidate_relation']=put(META/'CANDIDATE_RELATION.json',wire({
  'base':BASE,'original':report['base_source_before'],'candidate':report['source_before'],
  'leaves':patches['entries'],'full_source_domain_unchanged':True,'git_unchanged':True,
  'source_qualification_transferred':False}))
 require(read(ROOT/'tools/hia_selfhost_process_owner.py')[1]['sha256']=='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea','original owner bytes')
 require(read(ROOT/'tools/refresh_hia_derived.py')[1]['sha256']=='2fc336fe2bef7562a4a66f8286c2033096410b2b0223e0b70a099de9842905a4','fixed refresh bytes')
 for name,reference in held.items():require(read(Path(name))[1]==reference,'held metadata changed')
 require(snapshot(ROOT,True)==source_before and snapshot(ROOT/'.git')==git_before,'source or Git changed after preparation')
 require(snapshot(prefix)==final_prefix and snapshot(SITE)==site,'private tool domain changed')
 for name,reference in tools.items():require(read(Path(name))[1]==reference,'tool bytes changed')
 for name,reference in aliases.items():
  pp=Path(name);require({'lstat':stamp(pp.lstat()),'resolved':str(pp.resolve(strict=True)),'link':os.readlink(pp) if pp.is_symlink() else None}==reference,'tool alias changed')
 report['aliases']=aliases;report['held']=held;report['elapsed_seconds']=time.monotonic()-BEGAN
 require(report['elapsed_seconds']<=180,'metadata preparation deadline')
 report['status']='READY_CHECKED_AUTHORING_COMPONENT'
 report_ref=put(META/'REPORT.json',wire(report))
 config={'base':BASE,'tree':TREE,'root':str(ROOT),'output':str(OUT/'observation'),'source':report['source_before'],
  'git':report['git_before'],'tools':report['tool_files'],'prefix':str(prefix),'site':str(SITE),'prefix_files':report['dependency_route']['final'],
  'site_files':put(META/'SITE.json',wire(site)),'preparation':report_ref,'held':held,'children':{label:read(H/name)[1] for label,name in (
   ('source-controls','controls.py'),('authors-and-shapes','authors.py'))},
  'baseline_program':read(H/'BASELINE_PROGRAM.py')[1],
  'common':read(H/'common.py')[1],'run':read(H/'run.py')[1],'environment':clean,
  'qualification_seconds':180,'cleanup_seconds':3,'whole_seconds':570,
  'aliases':aliases,'source_qualified':False,'native_qualified':False,'component_only':True,'expected_source_bytes':293417836,'candidate_relation':report['candidate_relation']}
 put(OUT/'INPUT.json',wire(config))
 print(json.dumps({'status':report['status'],'source_files':len(source_before),'tool_files':len(tools),'elapsed_seconds':report['elapsed_seconds']}))
except BaseException:
 report['status']='FAIL_CHECKED_AUTHORING_PREPARATION';report['error']=traceback.format_exc()
 for label,root0,before0,skip0 in (('source',ROOT,source_before,True),('git',ROOT/'.git',git_before,False)):
  if before0 is None:continue
  try:
   after0=snapshot(root0,skip0);report[label+'_failed_after']=put(META/(label.upper()+'_FAILED_AFTER.json'),wire(after0))
   if after0!=before0:report['closure'].append(label+' changed')
  except BaseException as error:report['closure'].append({label:repr(error)})
 for name,reference in held.items():
  try:
   if read(Path(name))[1]!=reference:report['closure'].append({'held_changed':name})
  except BaseException as error:report['closure'].append({'held':name,'error':repr(error)})
 if not (META/'REPORT.json').exists():put(META/'REPORT.json',wire(report))
 raise
