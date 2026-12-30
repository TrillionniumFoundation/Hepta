import ast,hashlib,json,os,stat,subprocess,sys,time,traceback,unittest
from pathlib import Path
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);SITE=Path(sys.argv[3])
sys.path[:0]=[str(ROOT),str(SITE)]
began=time.monotonic();deadline=began+180
stage=json.loads(sys.argv[4])
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==b
 return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def capture(p):
 assert p.resolve(strict=True)==p
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not a.st_mode&0o022
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  st=lambda s:{k:getattr(s,k) for k in FIELDS}
  assert len(b)==a.st_size and st(a)==st(os.fstat(fd)) and st(a)==st(p.stat())
 finally:os.close(fd)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':st(a)}
def source():
 return {p.relative_to(ROOT).as_posix():capture(p) for p in sorted(ROOT.rglob('*')) if '.git' not in p.relative_to(ROOT).parts and (p.is_file() or p.is_symlink())}
commands=[]
def run(label,argv,limit=20):
 remaining=min(limit,deadline-time.monotonic())
 if remaining<=0:raise TimeoutError('shared component deadline exhausted')
 p=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=remaining,check=False)
 record={'label':label,'argv':argv,'returncode':p.returncode,'stdout':save(OUT/(label+'.stdout'),p.stdout),'stderr':save(OUT/(label+'.stderr'),p.stderr)}
 commands.append(record)
 if p.returncode:raise RuntimeError(record)
 return p
before=None
DEVELOPMENT_SELECTION='HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST'
development_selection_before=os.environ.get(DEVELOPMENT_SELECTION)
development_selection_owned=None
def restore_development_selection():
 global development_selection_owned
 if development_selection_owned is None:return
 expected=development_selection_owned;actual=os.environ.get(DEVELOPMENT_SELECTION)
 if development_selection_before is None:os.environ.pop(DEVELOPMENT_SELECTION,None)
 else:os.environ[DEVELOPMENT_SELECTION]=development_selection_before
 development_selection_owned=None
 assert actual==expected,'development selection changed during its original native tests'
 assert os.environ.get(DEVELOPMENT_SELECTION)==development_selection_before,'development selection restoration differs'
report={'schema':'hepta.hia.module-aarch64-component.v1','status':'STARTED','base':'ce965488cf4d488f1055b58a5b2d798c8974ae67','stage':stage,'claims':{'whole_release_qualified':False,'native_runner_execution':False,'physical_device_execution':False,'installed_MCP_target_changed':False,'backend_refinement_proved':False},'closure':[],'commands':commands}
try:
 import importlib.metadata
 versions={name:importlib.metadata.version(name) for name in ('jsonschema','z3-solver')}
 assert versions=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0'}
 report['dependencies']=versions
 if stage['generators']:
  for label,argv in (
   ('language-write',[sys.executable,'-B',str(ROOT/'tools/generate_hia_language_registry.py')]),
   ('support-write',[sys.executable,'-B',str(ROOT/'tools/generate_hia_selfhost_contract.py')]),
   ('language-check',[sys.executable,'-B',str(ROOT/'tools/generate_hia_language_registry.py'),'--check']),
   ('support-check',[sys.executable,'-B',str(ROOT/'tools/generate_hia_selfhost_contract.py'),'--check'])):
   run(label,argv)

 if stage['fixture']:
  assert development_selection_before is None,'development fixture requires an unselected input environment'
  from tools.qualify_hia_selfhost import build_seed,compile_stage
  from hepta.hia_core_lowering_selection import ABI_SOURCE,SCHEMA,UNIT_SCHEMA,checked_abi,installed_core_lowering
  from hepta import hia_program_native as original_backend
  fixture_root=OUT/'development-lowering';fixture_root.mkdir(mode=0o700)
  seed,seed_receipt=build_seed(fixture_root);compiler_raw=seed.read_bytes()
  abi_raw=(ROOT/ABI_SOURCE).read_bytes();abi=checked_abi(abi_raw)
  names=('core_lowering_pool',*abi['units']);assert len(names)==33 and len(set(names))==33
  refs={ABI_SOURCE:capture(ROOT/ABI_SOURCE)};units={};receipts=[]
  for name in names:
   relative='examples/hia_bootstrap/'+name+'.hepta'
   refs[relative]=capture(ROOT/relative);original=(ROOT/relative).read_bytes()
   folder=fixture_root/name;folder.mkdir(mode=0o700)
   image,receipt=compile_stage(folder,name,seed,original,image_format='seed-shared')
   image_ref=capture(image)
   manifest={'schema':UNIT_SCHEMA,'source_sha256':sha(original),'image_path':image.name,
             'image_sha256':image_ref['sha256'],'compiler_sha256':sha(compiler_raw)}
   manifest_ref=save(folder/'manifest.json',wire(manifest))
   units[name]=name+'/manifest.json'
   receipts.append({'name':name,'source':refs[relative],'manifest':manifest_ref,'image':image_ref,
                    'native_compile_receipt':receipt})
  assert seed.read_bytes()==compiler_raw and all(capture(Path(x['path']))==x for x in refs.values())
  bundle={'schema':SCHEMA,'abi_sha256':sha(abi_raw),'compiler_sha256':sha(compiler_raw),
          'unit_manifests':units}
  manifest=fixture_root/'manifest.json';manifest_ref=save(manifest,wire(bundle))
  selected=installed_core_lowering(str(manifest),vars(original_backend))
  assert selected is not None
  development_selection_owned=str(manifest)
  os.environ[DEVELOPMENT_SELECTION]=development_selection_owned
  report['development_selection']={'name':DEVELOPMENT_SELECTION,'before':development_selection_before,
   'selected':development_selection_owned,'scope':'original MachineSourceMapNativeTests and NativeLoweringModuleMapTests only'}
  report['development_lowering']=save(OUT/'DEVELOPMENT_LOWERING.json',wire({
      'scope':'EXPLICIT_DEVELOPMENT_ONLY','cold_qualification':False,
      'manifest':manifest_ref,'source_inputs':refs,'compiler':capture(seed),
      'seed_receipt':seed_receipt,'units':receipts,'unit_count':33}))
 before=source()
 report['source_before_tests']=save(OUT/'SOURCE_BEFORE_TESTS.json',wire(before))
 names=stage['tests']
 loader=unittest.TestLoader()
 suite=loader.loadTestsFromNames(names)
 def flatten(s):
  for t in s:
   if isinstance(t,unittest.TestSuite):yield from flatten(t)
   else:yield t
 ids=[t.id() for t in flatten(suite)]
 assert not loader.errors and len(ids)>0 and len(ids)==len(set(ids)) and sum(x.startswith('tests.test_hia_module_aarch64.') for x in ids)==stage['new_methods']
 save(OUT/'DISCOVERY.json',wire({'modules':names,'count':len(ids),'methods':ids}))
 class Result(unittest.TextTestResult):
  def __init__(self,*a,**k):super().__init__(*a,**k);self.records=[];self.started={}
  def startTest(self,t):self.started[t.id()]=time.monotonic();super().startTest(t)
  def stopTest(self,t):
   record={'id':t.id(),'elapsed_seconds':time.monotonic()-self.started[t.id()]}
   self.records.append(record)
   save(OUT/'progress'/('test-%04d.json'%len(self.records)),wire(record))
   super().stopTest(t)
 result=unittest.TextTestRunner(stream=sys.stderr,verbosity=2,resultclass=Result).run(suite)
 tests={'count':result.testsRun,'discovered':len(ids),'success':result.wasSuccessful(),'failures':[(str(t),e) for t,e in result.failures],'errors':[(str(t),e) for t,e in result.errors],'skipped':[(str(t),e) for t,e in result.skipped],'unexpected_successes':[str(t) for t in result.unexpectedSuccesses],'expected_failures':[(str(t),e) for t,e in result.expectedFailures],'records':result.records}
 report['tests']=save(OUT/'TESTS.json',wire(tests))
 from tools.run_hia_unittest_gate import complete_result
 assert complete_result(result,len(ids)),'original nonempty/anomaly-free unittest gate failed'
 assert result.testsRun==len(ids) and result.wasSuccessful() and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses,'complete finite regression did not pass'
 if stage['fixture']:
  restore_development_selection()
  report['development_selection']['restored_after_original_tests']=True
 if stage['qemu']:
  assert os.environ.get(DEVELOPMENT_SELECTION)==development_selection_before is None,'hosted AArch64 caller inherited a native development selection'
  from tools.qualify_hia_selfhost import build_seed,compile_stage
  from hepta.hia_core_module_graph_native import NativeCoreModuleGraph,SOURCE
  from hepta.hia_core_api import adapt_workspace_interfaces,build_module_workspace,link_module_workspace
  from hepta.hia_module_interface import AARCH64_TARGET
  from tests.test_hia_core_module_graph_native import project
  folder=OUT/'qemu';folder.mkdir(mode=0o700)
  seed,seed_receipt=build_seed(folder)
  image,graph_compile=compile_stage(folder,'actual-module-graph',seed,SOURCE.read_bytes(),image_format='seed-shared')
  image_bytes=image.read_bytes();native=NativeCoreModuleGraph(image_bytes,sha(image_bytes))
  wrapper,_=adapt_workspace_interfaces(project(increment=7),native=native,target=AARCH64_TARGET)
  checked,link=link_module_workspace(wrapper,native=native,target=AARCH64_TARGET)
  save(folder/'WORKSPACE.json',wire(wrapper));save(folder/'CORE.json',checked.canonical_bytes);save(folder/'LINK.json',wire(link))
  machine=folder/'modules.o'
  built=build_module_workspace(wrapper,machine,native=native,target=AARCH64_TARGET,timeout_seconds=min(60,deadline-time.monotonic()))
  save(folder/'BUILD.json',wire(built))
  assert built['binding']['linked_core_sha256']==checked.sha256 and len(checked.as_dict()['functions'])==2
  assert built['native']['binary_inventory']['undefined'] in ([],['abort'])
  assembly='.text\n.global _start\n_start:\n'
  for argument,expected in ((0,7),(41,48),(4294967295,6)):
   immediate=-1 if argument==4294967295 else argument
   assembly+='  mov w0, #'+str(immediate)+'\n  bl work\n  cmp w0, #'+str(expected)+'\n  b.ne failed\n'
  assembly+='  mov x0, #0\n  b done\nfailed:\n  mov x0, #91\ndone:\n  mov x8, #93\n  svc #0\n.global abort\nabort:\n  mov x0, #92\n  mov x8, #93\n  svc #0\n'
  save(folder/'caller.S',assembly.encode())
  run('qemu-caller',['/usr/lib/llvm-18/bin/clang','--target=aarch64-unknown-linux-gnu','-c','-x','assembler',str(folder/'caller.S'),'-o',str(folder/'caller.o')])
  run('qemu-link',['/usr/bin/ld.lld-18','-m','aarch64linux','-static','-z','noexecstack','-e','_start',str(machine),str(folder/'caller.o'),'-o',str(folder/'module.elf')])
  observed=run('qemu-execute',['/usr/bin/qemu-aarch64-static',str(folder/'module.elf')])
  assert observed.stdout==observed.stderr==b''
  report['qemu']={'status':'PASS_EMULATED_MODULE_CALLS','cases':[{'argument':a,'expected':b} for a,b in ((0,7),(41,48),(4294967295,6))],'emulated_execution':True,'native_runner_execution':False,'canonical_core_sha256':checked.sha256,'module_object':capture(machine),'final_elf':capture(folder/'module.elf'),'graph_image':capture(image),'compiler_receipt':seed_receipt,'graph_compile_receipt':graph_compile}
 report['status']='PASS_MODULE_AARCH64_COMPONENT'
except BaseException:
 report['status']='FAIL_MODULE_AARCH64_COMPONENT';report['error']=traceback.format_exc()
finally:
 try:
  restore_development_selection()
 except BaseException as e:report['closure'].append({'development_selection':repr(e)})
 if before is not None:
  try:
   after=source();report['source_after_tests']=save(OUT/'SOURCE_AFTER_TESTS.json',wire(after))
   if before!=after:report['closure'].append({'source':'changed during tests/QEMU'})
  except BaseException as e:report['closure'].append({'source':repr(e)})
 report['elapsed_seconds']=time.monotonic()-began
 if report['closure']:report['status']='FAIL_MODULE_AARCH64_CLOSURE'
 report['commands']=commands
 save(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'tests':report.get('tests'),'qemu_cases':len(report.get('qemu',{}).get('cases',[])),'closure':report['closure'],'elapsed_seconds':report['elapsed_seconds']},sort_keys=True))
sys.exit(0 if report['status']=='PASS_MODULE_AARCH64_COMPONENT' else 1)
