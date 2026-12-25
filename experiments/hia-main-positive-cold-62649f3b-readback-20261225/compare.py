"""Read-only source/log/immutable negative receipt audit; no cold replay."""
import ast,hashlib,json,subprocess,gzip
from pathlib import Path
D=Path(__file__).resolve().parent;G=D.parent/'hia-wave17-recovered/repo'
MAIN='62649f3b05e84ef1309837de52958ca6df8fb923';NEG='90a75296aa8fb3b4b02fa1d59b74695065d4170d';CUR='6e8abc278df6a687f5867f3125dba4bfe66153e5'
H=lambda b:hashlib.sha256(b).hexdigest();git=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(ref,path):return subprocess.check_output(['git','-C',str(G),'show',ref+':'+path])
def attrs(raw):
 d=ast.parse(raw);tops={x.name:ast.dump(x,include_attributes=False) for x in d.body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
 return d,tops
paths=('tools/qualify_hia_selfhost.py','tools/replay_hia_selfhost_cold.py','tools/hia_selfhost_native_observer.py','tools/generate_hia_selfhost.py','tools/generate_hia_selfhost_keyword_modules.py','examples/hia_bootstrap/selfhost.hepta','docs/HIA_SELFHOST_CORE_SUPPORT.json')
rows=[]
for path in paths:
 b=[read(ref,path) for ref in (MAIN,NEG,CUR)];rows.append({'path':path,'main_git_blob':git(b[0]),'negative_git_blob':git(b[1]),'current_git_blob':git(b[2]),'main_negative_current_equal':b[0]==b[1]==b[2]})
 if path.endswith('.py'):
  a,t=attrs(b[0]);c,u=attrs(b[2]);rows[-1]['top_level_ast_changed_common']=sorted(k for k in t.keys()&u.keys() if t[k]!=u[k]);rows[-1]['top_level_ast_added']=sorted(u.keys()-t.keys());rows[-1]['top_level_ast_removed']=sorted(t.keys()-u.keys())
def scheduler(ref):
 raw=read(ref,paths[0]);doc,tops=attrs(raw)
 def assign(name,node):
  for x in ast.walk(node):
   if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id==name for y in x.targets):
    return ast.literal_eval(x.value)
  raise ValueError(name)
 f=assign('QUALIFICATION_FAMILIES',doc);w=assign('QUALIFICATION_WORKERS',doc)
 owner=next((x for x in doc.body if isinstance(x,ast.FunctionDef) and x.name=='_qualification_phase_order'),None)
 if owner is None:owner=next(x for x in doc.body if isinstance(x,ast.FunctionDef) and x.name=='qualify')
 p=assign('priority',owner);order=(*p,*(x for x in f if x not in p));assert len(f)==19 and len(order)==19 and set(order)==set(f) and w==2
 labels=[(x,y) for x in order for y in ('original','modified')];return {'git_blob':git(raw),'workers':w,'family_inventory':list(f),'priority':list(p),'scheduled_labels':[{'family':x,'label':y,'position':i+1} for i,(x,y) in enumerate(labels)],'scheduled_count':len(labels),'selected_independent_flat_observer_helper': '_invoke_independent_flat_behavior' in tops,'collector_ast_sha256':H(tops['_collect_qualification_phases'].encode()),'merger_ast_sha256':H(tops['_merge_qualification_phases'].encode()),'run_phase_ast_sha256':H(tops['_run_qualification_phase'].encode()),'archive_pool_ast_sha256':H(tops['_PhaseArchivePool'].encode())}
s={k:scheduler(v) for k,v in [('main',MAIN),('wave21_negative',NEG),('wave41_source',CUR)]}
assert s['wave21_negative']==s['wave41_source'] and s['main']['family_inventory']==s['wave21_negative']['family_inventory']
assert all(s['main'][k]==s['wave21_negative'][k] for k in ('collector_ast_sha256','merger_ast_sha256','run_phase_ast_sha256','archive_pool_ast_sha256'))
rb=(D/'p2194-independent-readback.json').read_bytes();ph=(D/'p2194-phase-index.json').read_bytes();outergz=(D/'p2194-outer.json.gz').read_bytes()
assert git(rb)=='320e848a34c9e0a9a3528ab363050a44dc7093fa' and git(ph)=='0f2bbda2d11da11c6e443e57ef163939c7384667' and git(outergz)=='ed97ef67ca2bf32af62998bcf2d581837dc66c4e'
negative=json.loads(rb);phase=json.loads(ph);outer=json.loads(gzip.decompress(outergz));positive=json.loads((D/'ACTUAL-COLD-LOG-READBACK.json').read_bytes())
assert phase['completed']==11 and len(phase['phases'])==38 and phase['exceptions']==0 and outer['status']=='FAIL' and outer['nested_report_sha256'] is None
labels=[{'family':x['family'],'label':x['compiler_label'],'state':x['state'],'report_status':x.get('report_status')} for x in phase['phases']]
assert [(x['family'],x['label']) for x in labels]==[(x['family'],x['label']) for x in s['wave21_negative']['scheduled_labels']]
hashes=positive['actual_terminal_summary']['generation_sha256']+positive['actual_terminal_summary']['modified_generation_sha256'];negative_hashes=[negative['actual_generation_image_bytes'][k]['sha256'] for k in ('B1','B2','B3','M1','M2','M3')];assert hashes==negative_hashes
mainpos={(x['family'],x['label']):x['position'] for x in s['main']['scheduled_labels']}
for x in labels:x['main_scheduled_position_not_observed_phase_result']=mainpos[x['family'],x['label']]
report={'status':'ACTUAL_HOSTED_MAIN_COLD_LOG_POSITIVE_AND_IMMUTABLE_WAVE21_NEGATIVE_READONLY_SOURCE_AUDIT','main_commit':MAIN,'wave21_negative_commit':NEG,'wave41_source_tree':CUR,'source_blob_comparison':rows,'static_phase_schedules':s,'actual_positive_log_status':positive['actual_terminal_summary']['status'],'actual_positive_outer_checks_aggregate':{'passed':11,'total':11},'actual_positive_log_interval_seconds':positive['observed_log_interval_seconds'],'actual_positive_outer_report_sha256_observed_later':positive['later_actual_line1696_observed_cold_report_sha256'],'main_raw_cold_report_or_phase_bytes_observed':False,'main_individual_phase_timing_known':False,'main_phase_inventory_acceptance_inferred_from_original_gate_logic_only':True,'main_positive_and_negative_six_generation_hashes_equal':hashes,'negative_actual_completed_labels':11,'negative_actual_completed_checks':negative['actual_completed_phase_checks'],'negative_actual_wall_seconds':negative['actual_outer_wall_seconds'],'negative_actual_outer_checks':outer['checks'],'negative_actual_nested_report_absent':True,'negative_actual_phase_labels':labels,'negative_immutable_git_blobs':{'phase_index':git(ph),'independent_readback':git(rb),'outer_archive':git(outergz)},'hosted_python':'3.14.10','dot_historical_pinned_python':'3.14.4','different_hardware_runtime_and_source_schedule_confounding':True,'causal_performance_claim':False,'verification_skipped_or_changed':False,'new_cold_execution':False}
(D/'SOURCE-AND-NEGATIVE-COMPARISON.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('source_blob_comparison','static_phase_schedules','negative_actual_phase_labels')},sort_keys=True))
