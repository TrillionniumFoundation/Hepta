from pathlib import Path
import json,hashlib
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=Path('/tmp/hia24d-current/1953-hcl2'); c=base/'candidate'; cold=Path('/tmp/hia24d-current/1953-cold.json'); source=Path('/tmp/hia-wave9-convergence/source')
o=json.loads(cold.read_bytes()); q=json.loads((base/'qualification.json').read_bytes()); r=json.loads((c/'report.json').read_bytes())
assert q['status']=='NATIVE_FINITE_HCL2_POST_COLD_PASS' and r['status']=='NATIVE_FINITE_HCL2_CHILD_PASS'
assert o['source_manifest']==q['matching_source_manifest']==r['source_manifest'] and len(o['source_manifest'])==5365
for name,h in o['source_manifest'].items(): assert sha(source/name)==h
assert sha(cold)==r['cold_report_sha256'] and sha(o['nested_report'])==r['nested_report_sha256'] and sha('/tmp/hia24d-current/1953-cold.cold/qualification.evidence/B3.image.bin')==r['compiler_sha256']
assert sha(c/'report.json')==q['candidate_report_sha256'] and r['native_calls']==q['native_calls']==24 and r['native_refusals']==14 and len(r['observations'])==24
assert q['authority']==r['authority']=='DENY_ALL' and not r['compiler_limits_changed'] and not r['host_codegen_used'] and not r['production_activated'] and not q['production_activated']
assert {k:v for k,v in q['process_owner'].items() if k not in ('receipt_sha256','supervisor_returncode')}==json.loads((base/'process-owner.json').read_bytes()) and q['process_owner']['receipt_sha256']==sha(base/'process-owner.json') and q['process_owner']['supervisor_returncode']==0
own=q['process_owner']; assert own['returncode']==0 and own['exit_observed_before_deadline'] and own['cleanup']['observed_echild'] and not own['cleanup']['remaining_direct_children'] and own['qualification_seconds']==180 and own['cleanup_seconds']==3
roles=[]
for role in ('linker','producer'):
  im=c/f'hcl2-{role}.image.bin'; obj=c/f'{role}.P0.o'; a=c/f'{role}.L0.payload'; b=c/f'{role}.L1.payload'
  assert a.read_bytes()==b.read_bytes() and sha(a)==r['exact_selected_payload_sha256'][role] and sha(obj)==r['exact_selected_object_sha256'][role]
  rc=r['native_compile_receipts'][role]
  assert sha(im)==rc['produced_sha256'] and im.stat().st_size==rc['produced_bytes'] and rc['abi_status']==0 and rc['source_unchanged'] and sha(c/f'hcl2-{role}.input.bin')==rc['input_sha256'] and sha(c/f'hcl2-{role}.output.bin')==rc['output_sha256']
  roles.append({'role':role,'image_sha256':sha(im),'object_bytes':obj.stat().st_size,'object_sha256':sha(obj),'payload_bytes':a.stat().st_size,'payload_sha256':sha(a),'L0_L1_identical':True})
prior=json.load(open('hia-1702-evidence/1758-observed-hcl2.json')); assert prior['roles']==roles
out={'schema':'hepta.hia.dot.1953.hcl2-postcold-observation.v1','source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','source_tree':'bd3651b5ed81e4dbb8675caaa558d065f80ae31a','source_members_including_contract':5365,'runtime':'CPython 3.12.16, SQLite 3.55.0','status':q['status'],'authority':q['authority'],'native_calls':24,'native_refusals':14,'owner_echild':True,'owner_receipt_sha256':sha(base/'process-owner.json'),'candidate_report_sha256':sha(c/'report.json'),'qualification_sha256':sha(base/'qualification.json'),'matching_cold_sha256':sha(cold),'compiler_sha256':r['compiler_sha256'],'roles':roles,'compiler_limits_changed':False,'host_codegen_used':False,'production_activated':False,'installed_qualified':False,'source_builder_trace_qualified':False,'whole_cli_qualified':False,'whole_native_delivery_qualified':False}
Path('/tmp/hia-wave9-convergence/provenance/1953-observed-hcl2.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS')
