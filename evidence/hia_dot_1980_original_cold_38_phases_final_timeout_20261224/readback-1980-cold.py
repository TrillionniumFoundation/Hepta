from pathlib import Path
import json,hashlib
root=Path('/tmp/hia-wave10-convergence/source');base=Path('/tmp/hia24d-current');out=Path('/tmp/hia-wave10-convergence/provenance')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
p=base/'1980-cold.json';x=json.load(open(p));d=p.with_suffix('.cold');e=d/'qualification.evidence';owner=x['process_owner']
assert x['status']=='FAIL' and x['returncode']==-9 and owner['status']=='QUALIFICATION_TIMEOUT' and owner['cleanup']['observed_echild'] and not Path(x['nested_report']).exists() and x['nested_report_sha256'] is None
assert len(x['source_manifest'])==5374 and all(sha(root/n)==sha(d/'source'/n)==h for n,h in x['source_manifest'].items())
prior=base/'1953-cold.json';old=json.load(open(prior));assert old['status']=='COLD_SELFHOST_REPLAY_PASS';oe=prior.with_suffix('.cold')/'qualification.evidence'
idx=json.load(open(e/'phase-index.json'));assert idx['completed']==38 and idx['exceptions']==0 and len(idx['phases'])==38
rows=[];total=0
for a in idx['phases']:
 assert a['state']=='completed' and a['report_status']=='PASS'
 p1=Path(a['process_receipt']);r=json.load(open(p1));report=Path(a['report']);z=r['raw_artifacts'];f=json.load(open(report))
 assert r['returncode']==0 and sha(report)==r['report_sha256'] and z['every_original_byte_verified_before_retirement'] and sha(z['archive'])==z['archive_sha256']
 old_f=json.load(open(oe/report.name));assert f['checks']==old_f['checks'] and all(f['checks'].values())
 total+=len(f['checks'])
 rows.append({'family':a['family'],'label':a['compiler_label'],'phase_checks_count':len(f['checks']),'phase_checks_exact_prior':True,'report_sha256':sha(report),'receipt_sha256':sha(p1),'archive_sha256':z['archive_sha256'],'started_ns':r['started_monotonic_ns'],'archived_ns':r['archive_completed_monotonic_ns']})
assert total==5076
native=[]
for name in ['B1','B2','B3','M1','M2','M3']:
 p=e/(name+'.image.bin');q=oe/(name+'.image.bin');assert sha(p)==sha(q);native.append({'generation':name,'image_sha256':sha(p)})
refs=[]
for f in sorted(e.glob('reference-*.worker.json')):
 a=json.load(open(f));b=json.load(open(oe/f.name));assert a['reference_sha256']==b['reference_sha256'] and a['reference']==b['reference'];refs.append({'family':a['family'],'reference_sha256':a['reference_sha256'],'report_sha256':sha(f)})
assert len(refs)==17
def timeline(cold,records):
 start=next(z['monotonic_ns'] for z in cold['process_owner']['events'] if z['kind']=='qualification_started')
 return {'first_worker_offset_ns':min(r['started_monotonic_ns'] for r in records)-start,'last_archive_offset_ns':max(r['archive_completed_monotonic_ns'] for r in records)-start,'wall_elapsed_ns':cold['wall_elapsed_ns'],'last_family':max(records,key=lambda r:r['archive_completed_monotonic_ns'])['family'],'last_label':max(records,key=lambda r:r['archive_completed_monotonic_ns'])['compiler_label']}
current_records=[json.load(open(f)) for f in e.glob('phase-*.process.json')];prior_records=[json.load(open(f)) for f in oe.glob('phase-*.process.json')]
res={'schema':'hepta.hia.dot.1980.original-cold-late-aggregate-fail.v1','source_commit':'0a1c8234d24ab340d51db2eaf8ea43da21a56c1e','source_tree':'327c81632daa9a07bed1ef6a1fca444dd4ec2c20','original_outer_raw_sha256':sha(base/'1980-cold.json'),'original_prior_1953_outer_sha256':sha(prior),'current_original_status':'FAIL','all_origin_frozen_files_exact':True,'source_members':5374,'phase_reports_checks_count':total,'phase_reports_all_checks_equal_prior':True,'phase_index_sha256':sha(e/'phase-index.json'),'completed_phase_receipts_archive_hashes':rows,'all_six_raw_native_generation_image_hashes_equal_prior':native,'all_17_independent_reference_payloads_equal_prior':refs,'current_timeline':timeline(x,current_records),'prior_1953_pass_timeline':timeline(old,prior_records),'original_deadline_seconds':180,'original_cleanup_seconds':3,'owner_ECHILD':True,'actual_final_nested_report_present':False,'current_matching_cold_qualified':False,'prior_1953_matching_cold_qualified':True,'whole_native_delivery_qualified':False}
(out/'1980-cold-independent-readback.json').write_text(json.dumps(res,sort_keys=True,indent=2)+'\n')
print('FAIL preserved; 38 completed phase receipts,5076 separately true checks match previous,17 references and six raw native images same, no final report')
