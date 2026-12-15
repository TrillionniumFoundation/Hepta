from pathlib import Path
import hashlib,importlib.util,json,os,shutil,sys,time,traceback
ROOT=Path(__file__).absolute().parents[1]
OUT=Path(__file__).absolute().parent
DEP=ROOT/'dependencies'
sys.path.insert(0,str(DEP))
sys.dont_write_bytecode=True
def pin(path):
 raw=path.read_bytes()
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
record=json.loads((ROOT/'AUTHOR_DEPENDENCIES_V6.json').read_bytes())
assert record['passed']
files=[DEP/name for name in record['files']]
for side in ('retained','candidate'):
 files.extend(ROOT/side/name for name in ('tools/generate_hia_release_build_entry.py','tools/hia_release_build_entry_syscalls.S','examples/hia_bootstrap/release_build_entry.hepta','examples/hia_bootstrap/release_build_entry_packer.hepta','examples/hia_bootstrap/release_build_entry_bind.hepta'))
files.extend([Path(__file__),OUT/'hia_selfhost_process_owner.py'])
before={str(p):pin(p) for p in files}
for name,value in record['files'].items():assert before[str(DEP/name)]==value
tools={name:Path(shutil.which(name)).resolve() for name in ('as','objcopy','nm','objdump')}
tool_before={name:{'path':str(path),'pin':pin(path)} for name,path in tools.items()}
report={'schema':'hepta.audit.release-entry-parent-author-generation.v1','passed':False,'scope':'Unchanged ordinary author and complete verifier/render roundtrip; host mechanical adapter assembly only; no HIA/native executable is invoked','source_before':before,'host_tools_before':tool_before,'hia_product_executions':0,'runs':[]}
error=None
try:
 for side in ('retained','candidate'):
  path=ROOT/side/'tools/generate_hia_release_build_entry.py'
  spec=importlib.util.spec_from_file_location('release_entry_'+side,path)
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  started=time.monotonic_ns()
  outputs,metadata=module.render()
  observed={}
  for name,text in outputs.items():
   raw=text.encode()
   expected=ROOT/side/'examples/hia_bootstrap'/(name+'.hepta')
   assert expected.read_bytes()==raw,'full generated HIA differs: '+side+'/'+name
   observed[name]=pin(expected)
  assert set(observed)=={'release_build_entry','release_build_entry_packer','release_build_entry_bind'}
  report['runs'].append({'variant':side,'elapsed_ns':time.monotonic_ns()-started,'outputs':observed,'metadata':metadata,'all_full_bytes_equal':True})
 report['passed']=True
except BaseException:
 error=traceback.format_exc();report['error']=error
finally:
 after={}
 for p in files:
  try:after[str(p)]=pin(p)
  except BaseException:after[str(p)]={'error':traceback.format_exc()}
 report['source_after']=after
 tools_after={}
 for name,path in tools.items():
  try:tools_after[name]={'path':str(path),'pin':pin(path)}
  except BaseException:tools_after[name]={'error':traceback.format_exc()}
 report['host_tools_after']=tools_after
 report['inputs_preserved']=after==before and tools_after==tool_before
 report['passed']=report['passed'] and report['inputs_preserved']
 (OUT/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'passed':report['passed'],'runs':report['runs'],'inputs_preserved':report['inputs_preserved'],'error':error},sort_keys=True),flush=True)
if not report['passed']:raise SystemExit(1)
