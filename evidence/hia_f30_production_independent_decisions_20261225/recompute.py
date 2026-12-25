"""Independent exact three-terminal-scope decision; fourth is interrupted."""
from pathlib import Path
import json,hashlib,math,zipfile
p=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
prraw=(p/'preregister.json').read_bytes();pr=json.loads(prraw)
assert sha(prraw)=='75159598637331e382ace350e8ce155c5c0c4f1f42832c2deafc132c6915d90d'
rows=[]
for scope,remote in [('classic-primary',2055),('classic-heldout',2057),('keyword-primary',2059)]:
    c=(p/scope/'candidate/campaign.json').read_bytes();d=json.loads(c);custody=json.loads((p/(scope+'-publish')/'raw-custody.json').read_bytes())
    assert custody['original_raw_files']['candidate/campaign.json']['sha256']==sha(c)
    archive=p/(scope+'-complete-content.zip');assert sha(archive.read_bytes())==custody['packed_sha256']
    with zipfile.ZipFile(archive) as z:assert z.read(sha(c))==c
    o=(p/scope/'owner.json').read_bytes();owner=json.loads(o)
    assert owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
    assert d['preregister_sha256']==sha(prraw) and d['all_exact_actual_semantics'] is True and len(d['arms'])==8
    pairs=[]
    for i,j in pr['baseline_candidate_pair_indices']:
        x,y=d['arms'][i],d['arms'][j];assert x['side']=='A' and y['side']=='B'
        pairs.append({'baseline_arm':i,'candidate_arm':j,'wall_saving_ns':x['wall_ns']-y['wall_ns'],
                      'cpu_ratio':y['cpu_ns']/x['cpu_ns'],'wall_ratio':y['wall_ns']/x['wall_ns']})
    gc=math.prod(r['cpu_ratio'] for r in pairs)**.25;gw=math.prod(r['wall_ratio'] for r in pairs)**.25
    assert pairs==d['pairs'] and gc==d['geometric_cpu_ratio'] and gw==d['geometric_wall_ratio']
    met=all(r['wall_saving_ns']>=pr['metrics']['minimum_wall_saving_ns_each_pair'] for r in pairs) and gc<=pr['metrics']['maximum_geometric_cpu_ratio'] and gw<=pr['metrics']['maximum_geometric_wall_ratio']
    assert met==(d['status']=='SCOPED_MATERIAL_PASS')
    means={}
    for side in ('A','B'):
        means[side]={k:sum(a[k] for a in d['arms'] if a['side']==side)/4 for k in ('wall_ns','cpu_ns','sum_native_elapsed_ns')}
    rows.append({'scope':scope,'remote_terminal_pr':remote,'actual_terminal_report_sha256':sha(c),'actual_owner_sha256':sha(o),
                 'complete_raw_archive_sha256':custody['packed_sha256'],'actual_first_error_or_refusal':False,
                 'pairs':pairs,'geometric_cpu_ratio':gc,'geometric_wall_ratio':gw,
                 'pairs_meeting_1s':sum(r['wall_saving_ns']>=1000000000 for r in pairs),
                 'scope_means_ns':means,'material_threshold_met':met,'original_actual_scope_status':d['status']})
partial=(p/'keyword-heldout-interrupted-publish/interruption-report.json').read_bytes();x=json.loads(partial)
assert x['status']=='INCONCLUSIVE_TRANSPORT_INTERRUPTED_NO_ACTUAL_OWNER_TERMINAL' and x['actual_complete_arm_count']==0
assert not (p/'keyword-heldout/owner.json').exists() and not (p/'keyword-heldout/candidate/campaign.json').exists()
result={'schema':'hepta.hia.f30-production-preregister-incomplete-decision.v1','preregister_sha256':sha(prraw),
 'complete_three_independent_scopes':rows,'fourth_scope':{'scope':'keyword-heldout','remote_partial_pr':2061,'interruption_report_sha256':sha(partial),
 'counted_in_any_performance_statistic':False,'actual_complete_arm_count':0,'actual_completed_original_case_count':len(x['actual_original_completed_case_receipts']),
 'actual_requested_original_case_count':len(x['actual_original_requested_cases']),'original_terminal_owner_present':False},
 'preregistered_four_scope_completion':False,'full_preregistered_verdict':'INCOMPLETE_NO_POOLED_PERFORMANCE_VERDICT',
 'independent_terminal_scopes_all_material_thresholds_met':all(r['material_threshold_met'] for r in rows),
 'no_adoption_already_warranted_by_failed_independent_scope':any(not r['material_threshold_met'] for r in rows),
 'default_unchanged':True,'current_cold_qualified':False,'runtime_authority':False,'no_unchanged_repeat':True,
 'cross_scope_pooling':False,'between_classic_and_keyword_boot_transition_remote_pr':2058}
with (p/'decision-publish/decision.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(result,sort_keys=True))
