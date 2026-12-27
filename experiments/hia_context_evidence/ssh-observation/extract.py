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
parser.add_argument('--json-worker-root',type=Path)
parser.add_argument('--runtime-root',required=True,type=Path)
args=parser.parse_args()
r=args.root.resolve(strict=True)
dest=(args.json_worker_root or r).resolve(strict=True)
h=r/'Hepta'
head='0ef53ce37e3faf910b85c13d7d74c731cc16f481'
assert git(h,'rev-parse','HEAD')==head and not git(h,'status','--porcelain')
runtime='6a03cb4030f40aad6bacecc6c8a67f4a0cc66356'
qroot=args.runtime_root.resolve(strict=True);t=qroot/'hepta-runtime';app=qroot/'target-release/release/hepta-runtime'
assert git(t,'rev-parse','HEAD')==runtime and not git(t,'status','--porcelain')
pair=read(t/'config/hia-capacity-v97-m3-source-pair.json')
assert pair['hepta_source_sha']==head and pair['selfhost_support_sha256']==digest(h/'docs/HIA_SELFHOST_CORE_SUPPORT.json')
assert read(qroot/'source-pair.log')['default_worker_observed']
out=dict(schema='hia.capacity97.generation-replay.v1',hepta=head,runtime=runtime,hepta_tree=git(h,'rev-parse','HEAD^{tree}'),runtime_tree=git(t,'rev-parse','HEAD^{tree}'),runtime_binary_sha256=digest(app),binary_bytes=app.stat().st_size,worker_sha256=pair['default_worker_installation']['worker_sha256'],catalog_sha256=pair['catalog_sha256'],source_pair_record_sha256=digest(qroot/'source-pair.log'),installed_service_changed=False)
def subset(a,*keys):return {k:a[k] for k in keys}
def rec(path,*fields):
 v=read(path)
 return {**subset(v,*fields),'record_sha256':digest(path)}
out['cold']=rec(r/'cold.json','status','wall_elapsed_ns','generation_sha256','modified_generation_sha256')
c=read(r/'cold.json')
out['cold']['checks']=len(c['checks'])
assert c['status']=='COLD_SELFHOST_REPLAY_PASS' and len(c['checks'])==11 and all(c['checks'].values())
assert c['generation_sha256']==['fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c']*3
out['m0']=rec(r/'cap0/installation-result.json','status','native_calls')
out['m0']['manifest_sha256']=digest(r/'cap0/installation-files/module-manifest.json')
assert out['m0']['native_calls']==38
p=r/'generations'
a=read(p/'report.json');result=read(p/'result.json')
assert a['status']=='PASS' and result['report_sha256']==digest(p/'report.json') and a['inputs_sha256']==digest(p/'inputs.json')
g=out['generations']=rec(p/'report.json','status','completed_native_calls','completed_transitions','actual_owner_invocations','candidate_compiler_invocations','reference_compiler_invocations','controlled_interruption_invocations','all_published_products_reconciled_after_ECHILD','inputs_sha256')
g.update(stages=len(a['stages']),result_sha256=digest(p/'result.json'))
assert g['completed_native_calls']==175 and g['stages']==19 and g['completed_transitions']==3 and g['all_published_products_reconciled_after_ECHILD']
out['profiles']={}
for i,(name,suff,mfile,label,expected,obsfield) in enumerate([('direct','','module-generation-manifest.json','installation_native_calls_reconciled',16,'module_installation'),('core','-core','module-generation-core-manifest.json','core_native_calls_reconciled',1,'native_core_installation'),('json_core','-json','module-generation-json-core-manifest.json','json_native_calls_reconciled',2,'native_json_installation')]):
 entry=out['profiles'][name]={}
 d=r/('M3'+suff);mh=d/'installation-files'/mfile
 v=read(d/'installation-result.json')
 a=entry['installation']=rec(d/'installation-result.json','status','manifest_sha256',label,'manifest_published','original_guarded_storage_reconciled_after_ECHILD','worker_complete_compiler_object_executions','full_cold_qualification_inherited')
 assert a['manifest_published'] and a['manifest_sha256']==digest(mh) and a[label]==expected and not a['full_cold_qualification_inherited'] and not a['worker_complete_compiler_object_executions']
 assert v['owner']['status']=='OWNED_PROCESS_COMPLETED' and v['owner']['cleanup']['observed_echild'] and a['original_guarded_storage_reconciled_after_ECHILD']
 z=entry['interruption']=rec(r/('M3'+suff+'-hold')/'installation-result.json','status','reason','manifest_published','original_guarded_storage_reconciled_after_ECHILD')
 assert z['status']=='HOLD' and z['reason']=='CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED' and not z['manifest_published'] and z['original_guarded_storage_reconciled_after_ECHILD']
 assert not (r/('M3'+suff+'-hold')/'installation-files').exists()
 if i:
  src=r/('m3-controls'+suff)/'report.json'; k=read(src)
  ctl=entry['controls']=rec(src,'status','manifest_sha256','source_unchanged')
  ctl.update(package_accept=len(k['package_positives']),package_reject=len(k['package_rejections']),cases={})
  assert ctl['package_accept']==2 and ctl['package_reject']==12 and ctl['source_unchanged'] and ctl['manifest_sha256']==a['manifest_sha256']
  for item in k['native_cases']:
   v=item['result'];u=item['owner']
   assert u['status']=='OWNED_PROCESS_COMPLETED' and u['returncode']==0 and u['cleanup']['observed_echild'] and u['exit_observed_before_deadline'] and not u['timed_out']
   assert v['generated_object_invocations']==0 and v['status'].endswith('_PASS')
   q=ctl['cases'][item['case']]=dict(result_sha256=item['result_sha256'],status=v['status'],echild=True)
   q.update({key:len(v[key]) for key in ['native_input_rejections','actual_buffer_calls','retained_observation_rejections'] if key in v and v[key]})
   if item['case']=='complete':
    subject=q['input']=subset(v['complete_compiler'],'functions','blocks','operations','canonical_core_bytes','canonical_core_sha256')
    assert list(subject.values())==[126,1520,8057,1170912,'5c9153719bad39322172d5cf914edbe7a3a016bbbc308c29ab09cac29d636d0c']
 w=(dest if i==2 else r)/('m3-worker'+suff);src=w/'report.json';v=read(src)
 worker=entry['local_worker']=rec(src,'status','manifest_sha256')
 assert worker['manifest_sha256']==a['manifest_sha256'] and v['status'].endswith('_PASS') and len(v['checks'])==[16,18,19][i] and all(x is True for x in v['checks'].values())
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
 assert m['generation_selection']['manifest_sha256']==out['profiles']['direct']['installation']['manifest_sha256']
 selected=m['selected_profile']
 assert selected['compiler']['producer']==selected['backend']['producer']==selected['producer']
 assert selected['producer']['module_installation']==m['generation_selection']==m['module_selection']
 assert selected['backend']['output_kinds']==['object']
 assert m['scope']['object_only'] and not m['scope']['full_cold_qualification_passed']
 checks=m['checks'];assert all(v is True for v in checks.values())
 jobs=m['final_owned_jobs'];assert jobs and all(j['terminal_publication_confirmed'] and j['state']=='succeeded' and j['exit_code']==0 for j in jobs)
 refusal=m['generation_selection_refusals'];assert all(x['mcp_call'] is False and x['admission_succeeded'] is False and x['owner']['returncode']==2 and x['owner']['cleanup']['observed_echild'] and not x['owner']['timed_out'] for x in refusal.values())
 return dict(status=m['status'],report_sha256=digest(path/'report.json'),elapsed_ns=m['elapsed_ns'],profile=m['scope']['selected_profile'],calls=len(m['calls']),checks_passed=len(checks),all_checks_passed=True,final_owned_jobs=len(jobs),terminal_jobs_confirmed=True,generation_cli_refusals=len(refusal),generated_object_invocations=m['scope']['generated_object_invocations'],read_calls=sum(x['tool']=='hia_read' for x in m['calls']),transport_sessions=len(m['transport_sessions']),cleanup_errors=0)
def mcpall(paths):
 answer={}
 for n,path in zip(('direct','core','json_core'),paths):
  if path and (path/'report.json').exists() and (path/'report.json').stat().st_size>0:
   x=read(path/'report.json')
   if x['status']=='PASS':
    v=answer[n]=transport(path)
    item=out['profiles'][n]
    assert x['expected_object_observations']=={label:{'sha256':v2['sha256'],'bytes':v2['size']} for label,v2 in item['local_worker']['objects'].items()}
    field={'direct':'generation_selection','core':'native_core_selection','json_core':'native_json_selection'}[n]
    assert x[field]['manifest_sha256']==item['installation']['manifest_sha256']
    assert x['selected_profile']['producer'][{'direct':'module_installation','core':'native_core_installation','json_core':'native_json_installation'}[n]]==x[field]
    v.update(manifest_sha256=item['installation']['manifest_sha256'],runtime_binary_sha256=out['runtime_binary_sha256'])
    assert v['generation_cli_refusals']=={'direct':9,'core':11,'json_core':13}[n]
    assert v['profile']=='module-built-classic-v9-capacity-v97-generational'+{'direct':'','core':'-native-core','json_core':'-native-json-core'}[n]+'-object-development-v1'
 return answer


assert out['runtime_binary_sha256']=='adcf1bd1d8adb58ef614fbdc943c7a0342a7dd01836a29af979c71fa4c3a74c9'
out['cohorts']=[]
for size in (1,2,3):
 paths=[r/('candidate-mt'+str(i)+'-'+str(size)) for i in range(size)]
 valid=mcpall(paths)
 assert len(valid)==size
 out['cohorts'].append(valid)
fields=('hepta','runtime','hepta_tree','runtime_tree','runtime_binary_sha256','worker_sha256','source_pair_record_sha256','cohorts')
print(json.dumps({k:out[k] for k in fields},sort_keys=True,indent=2))
