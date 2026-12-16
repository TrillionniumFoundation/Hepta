"""Pure stdlib full-source peer for the explicit normal1918 observer. No project import."""
from pathlib import Path
import ast,difflib,hashlib,json,re
ROOT=Path(__file__).resolve().parent
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
names=('runtime_retained_observer.py','runtime_prebound_observer.py','runtime_observer.py','runtime_retained_workflow.yml','runtime_prebound_workflow.yml','runtime_workflow.yml','runtime_diff.diff','runtime_binding.diff')
raw={n:(ROOT/n).read_bytes() for n in names};s={k:v.decode() for k,v in raw.items()}
def diff(a,b,fa,fb):return ''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile=fa,tofile=fb))
computed=diff(s[names[0]],s[names[1]],'before/observe_native_prepare.py','after/observe_native_prepare.py')+diff(s[names[3]],s[names[4]],'before/workflow.yml','after/workflow.yml')
assert computed==s['runtime_diff.diff']
bound=diff(s[names[1]],s[names[2]],'prepared/observe_native_prepare.py','bound/observe_native_prepare.py')+diff(s[names[4]],s[names[5]],'prepared/workflow.yml','bound/workflow.yml')
assert bound==s['runtime_binding.diff']
def functions(text):return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
f0,f1,f2=map(functions,(s[names[0]],s[names[1]],s[names[2]]))
assert set(f0)==set(f1)==set(f2)
assert f1==f2
same=[n for n in f0 if f0[n]==f1[n]]
assert set(f0)-set(same)=={'capture'}
assert len(same)==17
def literals(text):
 out={}
 for n in ast.parse(text).body:
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
   try:out[n.targets[0].id]=ast.literal_eval(n.value)
   except (ValueError,TypeError):pass
 return out
lit=literals(s[names[2]])
for k,v in {'HEAD':'fe62f0480cb718afe8a41a6400768f5be3fb4a87','TREE':'4525c16bb627bfea843a6d1e444ca7d2c5d17585','SOURCE_COUNT':11446,'SOURCE_BYTES':713341935,'NATIVE_AUTHORITY_COUNT':1918,'CORE_PIPELINE_PROFILE':'current-core-native-pipeline-v1'}.items():assert lit[k]==v
marker=b'    begin, timed = time.monotonic(), False\n'
owners=[]
for n in names[:3]:
 assert raw[n].count(marker)==1
 at=raw[n].index(marker);owners.append(raw[n][at:at+1347])
assert owners[0]==owners[1]==owners[2]
assert pin(owners[2])['sha256']=='70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'
tail_marker=b'\nfinally:\n    post_errors = []\n'
tails=[]
for n in names[:3]:
 assert raw[n].count(tail_marker)==1
 tails.append(raw[n][raw[n].index(tail_marker):])
assert tails[0]==tails[1]==tails[2]
# The new physical map is recorded from the existing ordinary read, then enforced by the original finally.
cap=f2['capture']
assert cap.count('ordinary(')==f0['capture'].count('ordinary(')==1
assert "physical[row['path']] = stamp(info)" in cap
assert "set(physical) != set(source_physical_before)" in cap
assert "if name not in allowed:" in cap
assert "'source physical identity changed outside normal output domain'" in cap
assert "assert not after_errors and not unknown" in tails[2].decode()
assert 'def physical_source_snapshot' in s[names[2]]
assert len([n for n in ast.walk(ast.parse(s[names[2]])) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='physical_source_snapshot'])==0
for q in ("'original_module_seconds': 120","'original_contract_producer_seconds': 30","child.wait(timeout=600)","'--core-pipeline-profile', CORE_PIPELINE_PROFILE"):
 assert q in s[names[2]]
assert "contents: read" in s[names[5]] and "cancel-in-progress: false" in s[names[5]]
r={'schema':'hepta.platform.normal1918-observer-source-peer.v1','status':'SOURCE_REVIEW_GO','inputs':{n:pin(v) for n,v in raw.items()},'full_prepared_diff_reconstructed':True,'full_final_binding_diff_reconstructed':True,'shared_functions_unchanged':same,'changed_function':'capture','final_binding_all_functions_unchanged':True,'original_preparation_owner':pin(owners[2]),'original_finally_tail':pin(tails[2]),'source':{k:lit[k] for k in ('HEAD','TREE','SOURCE_COUNT','SOURCE_BYTES','NATIVE_AUTHORITY_COUNT','NATIVE_AUTHORITY_PIN')},'physical_capture_uses_existing_read':True,'physical_keys_complete_before_after':True,'outside_original_allowed_domain_physical_identity_enforced':True,'old_dead_physical_snapshot_helper_not_called':True,'prior_source_maps_were_bytes_mode_git_only':True,'execution_performed':False,'whole_cold_or_installed_qualification':False}
(ROOT/'STATIC_READBACK.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
print(json.dumps({'status':r['status'],'shared_functions':len(same),'owner':r['original_preparation_owner'],'tail':r['original_finally_tail']}))
