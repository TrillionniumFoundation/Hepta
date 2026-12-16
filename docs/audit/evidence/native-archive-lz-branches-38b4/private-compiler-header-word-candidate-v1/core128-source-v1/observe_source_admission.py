"""Portable old/new complete Core and explicit source-profile data controls."""
from pathlib import Path
import copy,hashlib,json,os,sys,time,traceback
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'admission-source'
OUT=ROOT/'admission-attempt001'
INPUTS_PIN={'bytes':39670,'git_blob':'68a80b57c23baf725e61e9563b2ed3a3f7f41c8f','sha256':'3ca101f469b6379315ae37f4e55d46f68821ef5a7120f3b0b0dc2c85b2ff9a1d'}
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def snapshot(path):
 st=path.lstat()
 if not path.is_file() or path.is_symlink():raise ValueError('input is not an ordinary file')
 return {'pin':pin(path.read_bytes()),'physical':{k:getattr(st,k) for k in ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}
def save(name,raw):
 path=OUT/name;path.parent.mkdir(exist_ok=True,parents=True)
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as stream:stream.write(raw)
 return pin(raw)
def main():
 started=time.monotonic_ns();OUT.mkdir(mode=0o700)
 manifest_raw=(ROOT/'ADMISSION_INPUTS.json').read_bytes();assert pin(manifest_raw)==INPUTS_PIN
 bound=json.loads(manifest_raw);assert len(bound['inputs'])==93
 paths=[Path(r['path']) for r in bound['inputs']]+[ROOT/'ADMISSION_INPUTS.json',Path(__file__).resolve()]
 before={str(p):snapshot(p) for p in paths}
 for r in bound['inputs']:assert before[r['path']]['pin']==r['pin']
 assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
 sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
 events=[]
 def audit(event,args):
  if event in {'subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'}:
   events.append({'event':event});raise RuntimeError('data-only observation forbids process creation')
  if event=='ctypes.dlopen' and args and args[0] is not None:
   events.append({'event':event,'library':str(args[0])});raise RuntimeError('data-only observation forbids loading a native product library')
 sys.addaudithook(audit)
 result={'schema':'hepta.audit.private-header-core128-source-observation.v1','passed':False,
 'scope':'portable complete source admission, typed two-module request generation and six data rejection controls',
 'default_127_profile_changed':False,'native_product_calls':0,'vm_calls':0,'external_assembler_calls':0,
 'target_mapped_or_executed':False,'new_128_native_qualification':False,'controls':[],'products':{}}
 error=None
 try:
  from hepta import hia_current_budgeted_core_contract as old
  from hepta import hia_private_header_core_contract as new
  from hepta import hia_default_native_pin,hia_native_helpers
  assert hia_default_native_pin.RELEASE_PIN is None and hia_native_helpers._SCOPE_OWNER is None
  old_raw=Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001/original.hepta').read_bytes()
  new_raw=(ROOT/'candidate-v2/examples/hia_bootstrap/selfhost_private_header_word.hepta').read_bytes()
  original=old.project_current_compiler_core(old_raw)
  old_requests_raw=old.prepare_current_core_object_requests(old_raw,original.projection_bytes)
  old_requests=json.loads(old_requests_raw)
  assert old_requests['all_127_current_functions_projected_once'] is True and len(old_requests['core_relations'])==127
  candidate=new.project_private_header_compiler_core(new_raw,old_raw)
  new_requests_raw=new.prepare_private_header_core_object_requests(new_raw,old_raw,candidate.projection_bytes)
  new_requests=json.loads(new_requests_raw)
  assert new_requests['all_128_private_header_functions_projected_once'] is True and len(new_requests['core_relations'])==128
  assert candidate.canonical_core==Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001/candidate.canonical.core.json').read_bytes()
  assert original.canonical_core==Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001/original.canonical.core.json').read_bytes()
  inverse=new_requests['inverse_core_relation']
  assert inverse['complete_canonical_inverse_equal'] is True and len(inverse['retargeted_call_sites'])==179
  for label,proj,req,raw in (('original',original,old_requests,old_requests_raw),('candidate',candidate,new_requests,new_requests_raw)):
   result['products'][label+'.projection.json']=save(label+'.projection.json',proj.projection_bytes)
   result['products'][label+'.requests.json']=save(label+'.requests.json',raw)
   assert len(req['module_requests'])==2
   assert [r['public_roots'] for r in req['module_requests']]==[['f0'],[]]
   for row in req['module_requests']:
    name=label+'.'+row['module']+'.bp.json';actual=wire(row['json_input'])
    assert actual==(ROOT/(label+'.'+row['module']+'.request-data.json')).read_bytes()
    result['products'][name]=save(name,actual)
   result['controls'].append({'name':label+'-complete-source-and-typed-requests','passed':True})
  # Same ABI values; only the diagnostic formula names its actual maximum index.
  nc=copy.deepcopy(new_requests['call_contract'])
  assert nc['frame_formula']=='(maximum_dense_ssa_index + 2) * 16 + 640'
  nc['frame_formula']='(local_slots + 2) * 16 + 640'
  assert nc==old_requests['call_contract']
  rejected=[]
  def rejection(name,thunk,exception):
   try:thunk()
   except exception as exc:
    row={'name':name,'passed':True,'rejected_as':type(exc).__name__,'message':str(exc)}
    result['controls'].append(row);rejected.append(row);return
   raise AssertionError(name+' was accepted')
  rejection('old-127-does-not-admit-private-128',lambda:old.project_current_compiler_core(new_raw),old.CurrentBudgetedCoreRejected)
  rejection('private-128-does-not-admit-old-127',lambda:new.project_private_header_compiler_core(old_raw,old_raw),new.CurrentBudgetedCoreRejected)
  rejection('private-source-byte-change-rejected',lambda:new.project_private_header_compiler_core(new_raw+b' ',old_raw),new.CurrentBudgetedCoreRejected)
  rejection('retained-source-byte-change-rejected',lambda:new.project_private_header_compiler_core(new_raw,old_raw+b' '),old.CurrentBudgetedCoreRejected)
  rejection('retained-projection-not-private-projection',lambda:new.check_private_header_core_projection(new_raw,old_raw,original.projection_bytes),new.CurrentBudgetedCoreRejected)
  changed=copy.deepcopy(new_requests);imp=changed['module_requests'][0]['json_input']['imports'][0]
  prior=imp['params'][0];imp['params'][0]='u64' if prior!='u64' else 'u8';assert imp['params'][0]!=prior
  changed_raw=wire(changed)
  result['products']['changed-import-request.data.json']=save('changed-import-request.data.json',changed_raw)
  rejection('typed-import-request-mutation-rejected',lambda:new.check_private_header_core_object_requests(new_raw,old_raw,candidate.projection_bytes,changed_raw),new.CurrentBudgetedCoreRejected)
  assert len(result['controls'])==8 and len(rejected)==6 and all(x['passed'] for x in result['controls'])
  result.update({'passed':True,'source_inventory':[dict(old.CURRENT_SOURCE),dict(new.CURRENT_SOURCE)],
   'complete_original_projection_and_request_retained':True,'complete_new_source_admitted':True,
   'all_four_bp_requests_equal_independent_graph_data':True,'complete_inverse_core_relation':inverse,
   'old_and_new_call_contract_identical_except_formula_label':True,
   'candidate_modules':[{'module':r['module'],'definitions':len(r['json_input']['core']['functions']),
    'imports':len(r['json_input']['imports']),'bp_json_pin':r['json_input_pin']} for r in new_requests['module_requests']],
   'unresolved':['actual frontend packets and object sizes','actual external ELF relocations and complete linker output',
    'separate explicit 128 normal builder and final selection receipt','machine-code behavior and budget equivalence outside the already observed finite calls','full cold chain']})
 except BaseException as exc:
  error=exc;result['error']=type(exc).__name__+': '+str(exc)
  save('error.traceback.txt',traceback.format_exc().encode())
 finally:
  try:
   after={str(p):snapshot(p) for p in paths}
   observed=sorted({str(Path(m.__file__).resolve()) for m in list(sys.modules.values())
    if getattr(m,'__file__',None) and str(Path(m.__file__).resolve()).startswith(str(SOURCE)+'/')})
   allowed={r['path'] for r in bound['inputs'] if r['path'].startswith(str(SOURCE)+'/')}
   result.update({'source_before':before,'source_after':after,'all_inputs_physical_and_bytes_unchanged':before==after,
    'observed_project_python':observed,'unexpected_project_python':sorted(set(observed)-allowed),
    'forbidden_events':events,'python_version':sys.version,'elapsed_ns':time.monotonic_ns()-started})
   if before!=after or events or result['unexpected_project_python']:result['passed']=False
  except BaseException as exc:
   result['passed']=False;result['final_readback_error']=type(exc).__name__+': '+str(exc)
   if error is None:error=exc
  save('RESULT.json',(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
  print(json.dumps({k:result[k] for k in ('passed','controls','products','native_product_calls','vm_calls','elapsed_ns') if k in result},ensure_ascii=False,sort_keys=True))
 if error is not None:raise error
 assert result['passed']
if __name__=='__main__':main()
