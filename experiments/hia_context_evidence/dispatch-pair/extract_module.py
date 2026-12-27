"""Extract a narrow development summary from the original, private qualification tree."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

def git(root,*args):
 return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args],text=True).strip()
def read(p):
 return json.loads(p.read_bytes())
def digest(p):
 return hashlib.sha256(p.read_bytes()).hexdigest()

if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
 raise SystemExit('use python3 -I -B')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('root',type=Path)
parser.add_argument('--transport',type=Path,nargs=2,metavar=('DIRECT','CORE'))
parser.add_argument('--build',choices=['release','dev'],required=True)
args=parser.parse_args()
r=args.root.resolve(strict=True)
h=r/'Hepta'
head='9628db1b819d5b7c1d2ea5fdb2836c347795802a'
assert git(h,'rev-parse','HEAD')==head and not git(h,'status','--porcelain')
runtime='4334fd2a23041b5e565cfdca1a8bd82b140b857b'
qroot=r.parent/'cancel-1'
t=qroot/'hepta-runtime';app=qroot/('target-release/release/hepta-runtime' if args.build=='release' else 'target/debug/hepta-runtime')
assert git(t,'rev-parse','HEAD')==runtime and not git(t,'status','--porcelain')
pair=read(t/'config/hia-capacity-v97-m3-source-pair.json')
assert pair['hepta_source_sha']==head and pair['selfhost_support_sha256']==digest(h/'docs/HIA_SELFHOST_CORE_SUPPORT.json')
assert read(qroot/'source-pair.log')['default_worker_observed'] and read(qroot/'source-pair.log')['hepta_source_sha']==head
assert pair['language_registry_sha256']==digest(h/'docs/HIA_LANGUAGE_REGISTRY.json')
out=dict(schema='hia.capacity97.module-replay.v1',hepta=head,runtime=runtime,hepta_tree=git(h,'rev-parse','HEAD^{tree}'),runtime_tree=git(t,'rev-parse','HEAD^{tree}'),runtime_binary_sha256=digest(app),binary_bytes=app.stat().st_size,worker_sha256=pair['default_worker_installation']['worker_sha256'],catalog_sha256=pair['catalog_sha256'],source_pair_record_sha256=digest(qroot/'source-pair.log'),installed_service_changed=False)
def subset(a,*keys):return {k:a[k] for k in keys}
def rec(path,*fields):
 v=read(path)
 return {**subset(v,*fields),'record_sha256':digest(path)}

out['profiles']={}
for i,(name,suff,loc,filename,obsfield) in enumerate([('direct','','cap0','module-manifest.json','module_installation'),('core','-core','m0-core','module-core-manifest.json','native_core_installation')]):
 entry=out['profiles'][name]={}
 m=r/loc/'installation-files'/filename
 log=r/loc/'installation-result.json'
 a=entry['installation']=rec(log,'status')
 a['manifest_sha256']=digest(m)
 if i==0:
  assert read(log)['native_calls']==38
  a['native_calls']=38
  f=r/'m0-admission/report.json'
  ad=read(f)
  assert ad['status']=='CURRENT_V9_CAPACITY_V97_MODULE_ADMISSION_CONTROLS_PASS' and ad['manifest_sha256']==digest(m)
  assert len(ad['positive_subjects'])==2 and len(ad['controls'])==12
  entry['admission']=dict(status=ad['status'],positive=2,controls=12,record_sha256=digest(f))
  f=r/'m0-bridge/bridge-controls.json'
  assert not (r/'m0-bridge/report.json').exists()
  q=entry['bridge']=rec(f,'status','native_hia_packer_calls','native_stub_calls','machine_stubs_are_observer_fixtures','all_input_refinement_proved')
  assert q['status']=='CAPACITY_V97_NATIVE_BRIDGE_AND_HIA_PACKER_CONTROLS_PASS' and q['native_hia_packer_calls']==2 and q['native_stub_calls']==5 and q['machine_stubs_are_observer_fixtures'] and not q['all_input_refinement_proved']
  assert read(f)['manifest_sha256']==digest(m)
  fresh=r/'m0-bridge-check/bridge-controls.json'
  fields=('status','schema','manifest_sha256','native_hia_packer_calls','native_stub_calls','all_input_refinement_proved','machine_stubs_are_observer_fixtures','source_sha256','original_packed_prefix_sha256','relocated_observer_prefix_sha256')
  assert subset(read(f),*fields)==subset(read(fresh),*fields)
  q.update(repeat_sha256=digest(fresh),repeat_common_fields_equal=len(fields))
 else:
  assert read(log)['new_core_native_compile_calls']==1 and read(log)['manifest_sha256']==digest(m) and read(log)['existing_module_native_calls']==38
  a['new_native_calls']=1
  f=r/'m0-controls/report.json';q=read(f)
  assert q['head']==head and q['source_unchanged'] and q['manifest_sha256']==digest(m) and q['status']=='ACTUAL_CURRENT_V9_CAPACITY_V97_NATIVE_CORE_CONTROLS_PASS'
  assert len(q['package_positives'])==2 and len(q['package_rejections'])==10 and len(q['native_cases'])==3
  ctrl=entry['controls']=dict(status=q['status'],package_accept=2,package_reject=10,cases={},record_sha256=digest(f))
  for child in q['native_cases']:
   own=child['owner'];v=child['result']
   assert own['status']=='OWNED_PROCESS_COMPLETED' and own['returncode']==0 and own['cleanup']['observed_echild'] and own['exit_observed_before_deadline'] and not own['timed_out']
   assert v['generated_object_invocations']==0 and v['status'].endswith('_PASS')
   ctrl['cases'][child['case']]=dict(status=v['status'],record_sha256=child['result_sha256'],echild=True)
 w=r/('m0-worker'+suff);src=w/'report.json';v=read(src)
 worker=entry['local_worker']=rec(src,'status','manifest_sha256')
 assert worker['manifest_sha256']==a['manifest_sha256'] and v['status'].endswith('_PASS') and len(v['checks'])==[15,17][i] and all(x is True for x in v['checks'].values())
 assert v['scope']['generated_object_invocations']==0 and v['scope']['object_only'] and not v['scope']['rust_mcp_exercised'] and v['complete_compiler']['fresh_worker_request_replay_equal']
 worker.update(checks=len(v['checks']),worker_calls=len(v['worker_calls']),tool_calls=len(v['tool_calls']),execution_refusals=len(v['execution_refusals']),generated_object_invocations=0,original_replay_equal=True,objects={})
 for key,name2,receipt in [('word','candidate.o','build-receipt.json'),('complete','complete-compiler.o','complete-compiler-build.json')]:
  obj=w/name2;u=read(w/receipt);b=u['native_build']['producer_receipt']
  assert digest(obj)==u['native_artifact']['sha256']==b['artifact_sha256'] and b['artifact_bytes']==obj.stat().st_size
  assert b[obsfield]['manifest_sha256']==worker['manifest_sha256']
  worker['objects'][key]=dict(sha256=digest(obj),size=obj.stat().st_size,receipt_sha256=digest(w/receipt))
assert not git(h,'status','--porcelain') and not git(t,'status','--porcelain')

def transport(path):
 m=read(path/'report.json')
 assert m['status']=='PASS' and m['scope']['generated_object_invocations']==0 and m.get('cleanup_errors',[])==[]
 assert m['environment_profile']=='private-local-ssh-v1' and m['scope']['development_only'] and not m['scope']['production_deployed']
 assert m['sources']==m['sources_after']=={'hepta':{'commit':head,'tree':out['hepta_tree']},'runtime':{'commit':runtime,'tree':out['runtime_tree']}}
 assert m['runtime_binary_sha256']==out['runtime_binary_sha256']
 assert m['module_selection']['manifest_sha256']==out['profiles']['direct']['installation']['manifest_sha256']
 selected=m['selected_profile']
 assert selected['compiler']['producer']==selected['backend']['producer']==selected['producer']
 assert selected['producer']['module_installation']==m['module_selection']
 assert selected['backend']['output_kinds']==['object']
 assert m['scope']['object_only'] and not m['scope']['full_cold_qualification_passed']
 checks=m['checks'];assert all(v is True for v in checks.values())
 jobs=m['final_owned_jobs'];assert jobs and all(j['terminal_publication_confirmed'] and j['state']=='succeeded' and j['exit_code']==0 for j in jobs)
 assert not m.get('generation_selection_refusals') and not m.get('generation_selection')
 return dict(status=m['status'],report_sha256=digest(path/'report.json'),elapsed_ns=m['elapsed_ns'],profile=m['scope']['selected_profile'],calls=len(m['calls']),checks_passed=len(checks),all_checks_passed=True,final_owned_jobs=len(jobs),terminal_jobs_confirmed=True,generated_object_invocations=m['scope']['generated_object_invocations'],read_calls=sum(x['tool']=='hia_read' for x in m['calls']),transport_sessions=len(m['transport_sessions']),cleanup_errors=0)
def mcpall(paths):
 answer={}
 for n,path in zip(('direct','core'),paths):
  if path and (path/'report.json').exists() and (path/'report.json').stat().st_size>0:
   x=read(path/'report.json')
   if x['status']=='PASS':
    v=answer[n]=transport(path)
    item=out['profiles'][n]
    assert x['expected_object_observations']=={label:{'sha256':v2['sha256'],'bytes':v2['size']} for label,v2 in item['local_worker']['objects'].items()}
    field={'direct':'module_selection','core':'native_core_selection'}[n]
    assert x[field]['manifest_sha256']==item['installation']['manifest_sha256']
    assert x['selected_profile']['producer'][{'direct':'module_installation','core':'native_core_installation','json_core':'native_json_installation'}[n]]==x[field]
    v.update(manifest_sha256=item['installation']['manifest_sha256'],runtime_binary_sha256=out['runtime_binary_sha256'])
    assert v['profile']=='module-built-classic-v9-capacity-v97'+{'direct':'','core':'-native-core','json_core':'-native-json-core'}[n]+'-object-development-v1'
 return answer

if args.transport:
 out['transport']=mcpall(args.transport)
 if len(out['transport'])!=2:
  raise SystemExit('two completed, distinct transport paths required')
print(json.dumps(out,sort_keys=True,indent=2))
