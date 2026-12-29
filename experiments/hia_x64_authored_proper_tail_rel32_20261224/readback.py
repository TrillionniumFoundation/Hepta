"""Independent repeated actual source-packet-code-proof/benchmark artifact custody."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes())
def need(x,m):
 if not x:raise ValueError(m)
checks=0;reports=[]
for g,b in [(H/'output',H/'benchmark'),(H/'output-repeat',H/'benchmark-repeat')]:
 q=json.loads((g/'generate.json').read_bytes());p=json.loads((g/'proof.json').read_bytes());r=json.loads((b/'report.json').read_bytes())
 for name,k in [('encoder.o','encoder_object_sha256'),('encoder.so','encoder_linked_sha256'),('record-controls.json','record_controls_sha256')]:need(h(g/name)==q[k],'native encoder custody');checks+=1
 need(h(H/'tail_encoder.hepta')==q['encoder_source_sha256'] and h(g/'generate.json')==r['generate_sha256'] and h(g/'proof.json')==r['proof_sha256'] and h(b/'driver')==r['driver_sha256'],'proof/source/driver chain');checks+=4
 for label,z in q['target_rows'].items():
  for ext,k in [('.hepta','source_sha256'),('.core.json','core_sha256'),('.packet','packet_sha256'),('.text','text_sha256'),('.o','object_sha256')]:need(h(g/(label+ext))==z[k],'actual native source/packet byte custody');checks+=1
  for obs in p['objects'][label]['queries']:need(h(g/(label+'-'+obs['name']+'.smt2'))==obs['sha256'],'exact proof query');checks+=1
  variant,dir=label.split('-');x=r['rows'][variant]['artifacts']['tail_'+dir];dest=b/variant;need(h(dest/('tail_'+dir+'.o'))==x['object_sha256']==z['object_sha256'] and h(dest/('tail_'+dir+'.so'))==x['linked_sha256'] and x['actual_loaded_before']==x['actual_loaded_after']==z['text_sha256'],'actual linked and loaded byte identity');checks+=2
  for a,m in zip(z['native_call_displacement_records'],p['objects'][label]['stack_model']['rel32']):need(a['kind']==m['kind'] and a['pc']==m['pc'] and a['target_offset']==m['target'] and int.from_bytes(bytes.fromhex(a['native_bytes'])[1:],'little',signed=True)==m['signed_disp32'],'native computed rel32 independently decoded');checks+=1
 for variant,v in r['rows'].items():
  dest=b/variant;stock=q['target_rows'][variant+'-forward'];need(h(g/(variant+'-stock.o'))==v['artifacts']['stock']['object_sha256']==stock['stock_object_sha256'] and h(g/(variant+'-stock.so'))==v['artifacts']['stock']['linked_sha256']==stock['stock_linked_sha256'],'stock exact source');checks+=2
  for k in ('stock','cpp','rust','call_forward','call_backward'):
   z=v['artifacts'][k];need(h(dest/(k+'.o'))==z['object_sha256'] and h(dest/(k+'.so'))==z['linked_sha256'],'comparison custody');checks+=2
  for k,z in v['corpus'].items():need(h(dest/(k+'.bin'))==z['sha256'],'input corpus exact');checks+=1
  need(h(dest/'actual-driver.json')==v['actual_driver_sha256'] and json.loads((dest/'actual-driver.json').read_bytes())==v['timing_observations'],'raw actual ABI/timing observations');checks+=1
 for c in p['controls']:
  if 'proof' in c:
   for v in c['proof']['queries']:need(h(g/(c['case']+'-'+v['name']+'.smt2'))==v['sha256'],'exact semantic mutant query');checks+=1
 reports.append({'generate_sha256':h(g/'generate.json'),'proof_sha256':h(g/'proof.json'),'report_sha256':h(b/'report.json'),'native_record_calls':q['native_record_calls'],'native_record_refusals':q['native_record_refusals'],'actual_native_rel32_transfers':q['native_actual_target_rel32_transfers'],'actual_full_abi_calls':r['actual_full_abi_calls'],'timed_calls':r['timed_calls']})
need(reports[0]['generate_sha256']==reports[1]['generate_sha256'] and reports[0]['proof_sha256']==reports[1]['proof_sha256'],'native encoder/targets and proof repeat byte exact');old=json.loads((H/'output/old-checker-refusals.json').read_bytes());need(len(old)==12 and all(not x['ok'] for x in old),'existing 12 specialized refusals unchanged')
old_native=json.loads((H/'output/old-native-tag3-refusals.json').read_bytes());need(len(old_native['observations'])==4 and all(x['refused'] and x['actual_result']==0 for x in old_native['observations']),'old actual native tag3 unchanged refusals')
print(json.dumps({'status':'INDEPENDENT_PERSISTED_TWO_RUN_NATIVE_CALL_TAIL_READBACK_PASS','identity_checks':checks,'actual_runs':reports,'old_checker_refusals':12,'old_native_tag3_refusals':4,'no_mutants_executed':True,'production':False},sort_keys=True,indent=2))
