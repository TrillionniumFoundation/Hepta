from pathlib import Path
import json,hashlib
root=Path('/tmp/hia-wave9-convergence/source');base=Path('/tmp/hia24d-current');out=Path('/tmp/hia-wave9-convergence/provenance')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
p=base/'1953-keyword.json';x=json.loads(p.read_bytes());d=base/'1953-keyword.evidence';owner=x['process_owner'];assert x['status']=='FAIL' and x['checks']['owned_descendant_cleanup_confirmed'] and x['checks']['source_and_predecessor_custody_unchanged'] and not x['checks']['nested_native_qualification_pass']
assert owner['status']=='QUALIFICATION_TIMEOUT' and owner['returncode']==-9 and owner['cleanup']['observed_echild'] and owner['qualification_seconds']==180 and owner['cleanup_seconds']==3
cold=json.loads((base/'1953-cold.json').read_bytes());assert cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['source_manifest']==x['source_manifest'] and len(x['source_manifest'])==5365
assert all(sha(root/n)==h for n,h in x['source_manifest'].items())
idx=json.loads((d/'phase-index.json').read_bytes());assert idx['completed']==32 and idx['exceptions']==0 and len(idx['phases'])==38
start=next(e['monotonic_ns'] for e in owner['events'] if e['kind']=='qualification_started');rows=[]
for row in idx['phases']:
 fam,label=row['family'],row['compiler_label'];a=d/f'phase-{fam}-{label}.activity.json';activity=json.loads(a.read_bytes())
 assert activity['diagnostic_only'] and not activity['qualification_authority']
 events={e['stage']:e['monotonic_ns'] for e in activity['events']}
 result={'family':fam,'label':label,'index_state':row['state'],'activity_stage':activity['current_stage'],'activity_file_sha256':sha(a),'all_activity_events':activity['events'],'last_event_offset_ns':max(events.values())-start}
 if row['state']=='completed':
  r=Path(row['process_receipt']);rep=Path(row['report']);j=json.loads(r.read_bytes());z=j['raw_artifacts']
  assert j['returncode']==0 and sha(rep)==j['report_sha256'] and sha(z['archive'])==z['archive_sha256'] and z['every_original_byte_verified_before_retirement']
  result.update({'report_sha256':sha(rep),'receipt_sha256':sha(r),'archive_sha256':z['archive_sha256'],'child_wall_ns':events['native_finished']-events['child_started'],'archive_wall_ns':events['archive_complete']-events['archive_started']})
 else:assert not activity['raw_archive_completed']
 rows.append(result)
gens=[]
for tag in ('B1','B2','B3','M1','M2','M3'):
 f=d/(tag+'.generation.json');j=json.loads(f.read_bytes());assert j['label']==tag
 pins={k:v['sha256'] for k,v in j['components'].items()}
 for k,v in j['components'].items():
  assert sha(v['path'])==v['sha256'] and sha(v['source_path'])==v['source_sha256']
 assert sha(j['bundle']['path'])==j['bundle']['sha256']
 gens.append({'label':tag,'receipt_sha256':sha(f),'component_sha256':pins,'bundle_sha256':j['bundle']['sha256']})
assert gens[0]['component_sha256']==gens[1]['component_sha256']==gens[2]['component_sha256']
assert gens[0]['bundle_sha256']==gens[1]['bundle_sha256']==gens[2]['bundle_sha256']
assert gens[4]['component_sha256']==gens[5]['component_sha256'] and gens[4]['bundle_sha256']==gens[5]['bundle_sha256'] and gens[3]['bundle_sha256']!=gens[4]['bundle_sha256']
refs=[]
for f in sorted(d.glob('reference-*.worker.json')):
 a=json.loads(f.read_bytes());refs.append({'family':a['family'],'reference_sha256':a['reference_sha256'],'report_sha256':sha(f)})
assert len(refs)==17
result={'schema':'hepta.hia.dot.1953.keyword-original-timeout-readback.v1','source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','source_tree':'bd3651b5ed81e4dbb8675caaa558d065f80ae31a','classic_current_cold_sha256':sha(base/'1953-cold.json'),'keyword_outer_raw_sha256':sha(p),'status':'FAIL','owner_status':owner['status'],'owner_echild':True,'qualification_budget_seconds':180,'cleanup_budget_seconds':3,'source_manifest_members':len(x['source_manifest']),'exact_source_and_predecessor_preserved':True,'actual_completed_phase_count':32,'actual_required_phase_count':38,'phase_index_sha256':sha(d/'phase-index.json'),'phase_activity':rows,'six_generation_raw_byte_readbacks':gens,'independent_reference_count':len(refs),'reference_reports':refs,'nested_full_report_admitted':False,'keyword_current_qualified':False,'classic_current_qualified':True,'whole_native_delivery_qualified':False}
(out/'1953-keyword-independent-readback.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print('FAIL preserved, exact 32 phase receipts, six generation pins, 17 independent references')
