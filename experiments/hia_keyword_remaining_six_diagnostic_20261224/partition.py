"""Read-only timing partition from actual receipts, not a reconstructed gate."""
import argparse,collections,hashlib,json,zipfile
from pathlib import Path
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())
def run(a):
    c=a.fresh;pre=read(c/'preflight.json');fresh=read(c/'result.json');old=pre['old_phase_activity'];done=[x for x in old if x['state']=='completed'];pending=[x for x in old if x['state']=='pending']
    start=read(a.classic/'process-owner.json.request.json')['started_ns'];classic={}
    for p in (a.classic/'qualification.evidence').glob('phase-*.process.json'):
        x=read(p);r=read(p.with_name(p.name.replace('.process.json','.json')))
        classic[x['family'],x['compiler_label']]={'worker_wall_ns':x['wall_elapsed_ns'],'body_ns':r['elapsed_ns'],'first_child_start_from_outer_ns':x['started_monotonic_ns']-start,'receipt_sha256':sha(p.read_bytes())}
    assert len(classic)==38
    by_family=collections.defaultdict(lambda:{'old_keyword_completed_worker_wall_ns':0,'old_keyword_completed_body_ns':0,'classic_worker_wall_ns':0,'classic_body_ns':0,'labels':0})
    for x in done:
        y=classic[x['family'],x['label']];row=by_family[x['family']]
        row['old_keyword_completed_worker_wall_ns']+=x['worker_wall_ns'];row['old_keyword_completed_body_ns']+=x['phase_body_ns']
        row['classic_worker_wall_ns']+=y['worker_wall_ns'];row['classic_body_ns']+=y['body_ns'];row['labels']+=1
    rows=[]
    for r in fresh['rows']:
        p=c/'phase-runs'/(r['family']+'-'+r['label']+'.zip');groups=collections.defaultdict(lambda:{'receipts':0,'native_elapsed_ns':0,'receipt_wall_ns':0})
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if not name.endswith('.receipt.json'):continue
                v=json.loads(z.read(name))
                if type(v.get('native_elapsed_ns')) is int:
                    g=groups[v.get('format','unknown')];g['receipts']+=1;g['native_elapsed_ns']+=v['native_elapsed_ns'];g['receipt_wall_ns']+=v.get('wall_elapsed_ns',0)
        assert sum(v['receipts'] for v in groups.values())==r['direct_receipt_count']
        assert sum(v['native_elapsed_ns'] for v in groups.values())==r['direct_native_elapsed_ns']
        assert sum(v['receipt_wall_ns'] for v in groups.values())==r['direct_receipt_wall_ns']
        rows.append({'family':r['family'],'label':r['label'],'fresh_scoped_worker_wall_ns':r['worker_wall_ns'],'fresh_scoped_body_ns':r['phase_body_ns'],'fresh_scoped_archive_wall_ns':r['archive_wall_ns'],'fresh_scoped_archive_wait_ns':r['archive_wait_ns'],'fresh_direct_receipt_groups':dict(groups),'classic_same_source_original_profile':classic[r['family'],r['label']]})
    original={'first_child_from_outer_ns':min(x['events_from_outer_start_ns']['child_started'] for x in old if 'child_started' in x['events_from_outer_start_ns']),
        'first_scheduled_from_outer_ns':min(x['events_from_outer_start_ns']['scheduled'] for x in old),
        'worker_wall_sum_32_ns':sum(x['worker_wall_ns'] for x in done),'body_sum_32_ns':sum(x['phase_body_ns'] for x in done),
        'archive_wall_sum_32_ns':sum(x['events_from_outer_start_ns']['archive_complete']-x['events_from_outer_start_ns']['archive_started'] for x in done),
        'last_completed_archive_from_outer_ns':max(x['events_from_outer_start_ns']['archive_complete'] for x in done),
        'missing_activity':pending,'reference_worker_wall_sum_ns':sum(x['wall_elapsed_ns'] for x in pre['reference_records'].values()),
        'native_generation_entry_sum_ns':sum(c['native_elapsed_ns'] for g in pre['generation_records'] for c in g['native_calls']),
        'native_generation_receipt_wall_sum_ns':sum(c['wall_elapsed_ns'] for g in pre['generation_records'] for c in g['native_calls'])}
    result={'status':'ACTUAL_KEYWORD_REMAINING_SIX_TIMING_PARTITION','origin_original_full_keyword_status':'FAIL','scope_fresh_remaining_six_status':'PASS','original_full_keyword_qualified':False,'original_keyword':original,'classic_current_original_scope':{'first_worker_from_outer_ns':min(x['first_child_start_from_outer_ns'] for x in classic.values()),'worker_wall_sum_38_ns':sum(x['worker_wall_ns'] for x in classic.values()),'source_phase_count':38},'original_keyword_completed_families_vs_classic_same_source':dict(by_family),'fresh_scoped_rows':rows,'fresh_scope_totals':{k:sum(x[k] for x in fresh['rows']) for k in ('worker_wall_ns','phase_body_ns','direct_native_elapsed_ns','archive_wall_ns','archive_raw_bytes','archive_packed_bytes')},'fresh_scoped_elapsed_ns':fresh['scoped_elapsed_ns'],'interpretation':'Original multi children first observed around 176s, with around four seconds before unchanged deadline. Fresh same-input multi alone needs about fourteen seconds; subsequent two families still required. Multi linked-selfhost fresh stdlib child receipt wall dominates native slices. Original and scoped runs are distinct observations; no reconstructed full gate, causal speed attribution or changed cap.'}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('fresh','classic','output'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
