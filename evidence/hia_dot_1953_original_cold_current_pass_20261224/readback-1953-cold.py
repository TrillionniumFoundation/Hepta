from pathlib import Path
import json,hashlib
root=Path('/tmp/hia-wave9-convergence/source');base=Path('/tmp/hia24d-current');out=Path('/tmp/hia-wave9-convergence/provenance')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
p=base/'1953-cold.json';cold=json.loads(p.read_bytes());assert cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0 and all(cold['checks'].values()) and len(cold['checks'])==11
n=Path(cold['nested_report']);nested=json.loads(n.read_bytes());assert sha(n)==cold['nested_report_sha256'] and nested['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(nested['checks'].values()) and len(nested['checks'])==5157
assert cold['source_manifest']==nested['source_manifest'] and len(cold['source_manifest'])==5365
frozen=n.parent/'source'
for name,expected in cold['source_manifest'].items():assert sha(root/name)==sha(frozen/name)==expected,name
original=json.loads((base/'1844-cold.json').read_bytes());old=json.loads(Path(original['nested_report']).read_bytes())
assert old['checks']==nested['checks']
assert cold['generation_sha256']==original['generation_sha256'] and cold['modified_generation_sha256']==original['modified_generation_sha256']
e=n.parent/'qualification.evidence';index=json.loads((e/'phase-index.json').read_bytes());assert index['completed']==38 and index['exceptions']==0 and len(index['phases'])==38
rows=[]
for a in index['phases']:
 assert a['state']=='completed' and a['report_status']=='PASS'
 p=Path(a['process_receipt']);r=json.loads(p.read_bytes());report=Path(a['report']);z=r['raw_artifacts']
 assert r['returncode']==0 and sha(report)==r['report_sha256'] and z['every_original_byte_verified_before_retirement'] and sha(z['archive'])==z['archive_sha256']
 rows.append({'family':a['family'],'compiler_label':a['compiler_label'],'worker_pid':r['worker_pid'],'report_sha256':sha(report),'process_receipt_sha256':sha(p),'archive_sha256':z['archive_sha256'],'archive_bytes':z['packed_bytes'],'archive_files':z['files'],'worker_wall_ns':r['wall_elapsed_ns']})
refs=[]
for item in sorted(e.glob('reference-*.worker.json')):
 a=json.loads(item.read_bytes());o=json.loads((base/'1844-cold.cold/qualification.evidence'/item.name).read_bytes())
 assert a['reference_sha256']==o['reference_sha256'] and a['reference']==o['reference']
 refs.append({'family':a['family'],'reference_sha256':a['reference_sha256'],'file_sha256':sha(item)})
assert len(refs)==17
owner=cold['process_owner'];assert owner['status']=='OWNED_PROCESS_COMPLETED' and not owner['timed_out'] and owner['exit_observed_before_deadline'] and owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
result={'schema':'hepta.hia.dot.1953-cold-independent-readback.v1','source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','source_tree':'bd3651b5ed81e4dbb8675caaa558d065f80ae31a','original_cold_report_sha256':sha(base/'1953-cold.json'),'original_nested_report_sha256':sha(n),'source_manifest_members':len(cold['source_manifest']),'all_origin_and_frozen_source_bytes_exact':True,'outer_checks':cold['checks'],'all_5157_checks_equal_prior_1844_success':True,'all_six_native_generation_hashes_equal_prior_1844':True,'phase_index_sha256':sha(e/'phase-index.json'),'phase_receipts_archive_hashes_independently_verified':rows,'all_17_reference_payloads_equal_prior_1844':refs,'actual_wall_elapsed_ns':cold['wall_elapsed_ns'],'original_owner_status':owner['status'],'original_owner_ECHILD':owner['cleanup']['observed_echild'],'qualification_budget_seconds':180,'cleanup_budget_seconds':3,'matching_current_bounded_cold_qualified':True,'stable_repeated_current_cold_qualified':False,'whole_native_delivery_qualified':False,'ordinary_default_service_qualified':False}
(out/'1953-cold-independent-readback.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print('PASS exact',len(rows),'phase receipts/archives',len(refs),'references',len(cold['source_manifest']),'source files')
