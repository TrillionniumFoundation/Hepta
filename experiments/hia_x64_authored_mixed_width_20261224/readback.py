"""Independent exact full repeated local native packet/proof/machine and benchmark custody."""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes())
def need(x,m):
 if not x:raise ValueError(m)
checks=0;reports=[]
for g,b in [(H/'output-final',H/'benchmark-final'),(H/'output-repeat',H/'benchmark-repeat')]:
 q=json.loads((g/'generate.json').read_bytes());p=json.loads((g/'proof.json').read_bytes());r=json.loads((b/'report.json').read_bytes())
 for f,k in [('encoder.o','encoder_object_sha256'),('encoder.so','encoder_linked_sha256'),('record-controls.json','record_controls_sha256')]:need(h(g/f)==q[k],'encoder custody');checks+=1
 need(h(H/'mixed_encoder.hepta')==q['encoder_source_sha256'] and h(g/'generate.json')==r['generate_sha256'] and h(g/'proof.json')==r['proof_sha256'] and h(b/'driver')==r['driver_sha256'],'source/proof/driver chain');checks+=4
 for label,z in q['target_rows'].items():
  for ext,k in [('.hepta','source_sha256'),('.core.json','core_sha256'),('.packet','packet_sha256'),('.text','text_sha256'),('.o','object_sha256'),('-stock.o','stock_object_sha256'),('-stock.so','stock_linked_sha256')]:need(h(g/(label+ext))==z[k],'actual source/machine');checks+=1
  for x in p['objects'][label]['queries']:need(h(g/(label+'-'+x['name']+'.smt2'))==x['sha256'],'exact proof query');checks+=1
  v=r['rows'][label];dest=b/label;need(v['core_sha256']==z['core_sha256'] and v['artifacts']['native_hia_mixed']['object_sha256']==z['object_sha256'] and v['artifacts']['native_hia_mixed']['text_sha256']==z['text_sha256'] and v['artifacts']['native_hia_mixed']['loaded_before_after_same'],'native actual target proof binding');checks+=1
  for k,x in v['artifacts'].items():need(h(dest/(k+'.o'))==x['object_sha256'] and h(dest/(k+'.so'))==x['linked_sha256'],'exact actual comparison artifacts');checks+=2
  for k,x in v['corpus'].items():need(h(dest/(k+'.bin'))==x['sha256'] and x['nonzero_x_upper_bits']==x['rows'] and x['nonzero_y_upper_bits']==x['rows'],'upper-bit input corpus');checks+=1
  need(h(dest/'actual-driver.json')==v['actual_driver_sha256'] and json.loads((dest/'actual-driver.json').read_bytes())==v['timing_observations'],'exact full driver output');checks+=1
 for x in p['controls']:
  if 'result' in x:
   for row in x['result']['queries']:need(h(g/(x['case']+'-'+row['name']+'.smt2'))==row['sha256'],'exact mutant query');checks+=1
 reports.append({'generate_sha256':h(g/'generate.json'),'proof_sha256':h(g/'proof.json'),'actual_report_sha256':h(b/'report.json'),'native_record_calls':q['native_record_calls'],'native_record_refusals':q['native_record_refusals'],'actual_full_abi_calls':r['actual_full_abi_calls'],'timed_calls':r['timed_calls']})
need(reports[0]['generate_sha256']==reports[1]['generate_sha256'] and reports[0]['proof_sha256']==reports[1]['proof_sha256'],'repeat native/proof byte exact')
old=json.loads((H/'output-final/old-checker-refusals.json').read_bytes());need(len(old)==6 and all(not x['ok'] for x in old),'existing six actual checker refusals')
# Initial actual ge native driver succeeded; independent receipt serializer rejected exact checksum string vs integer, no full report.
partial=H/'benchmark/ge/actual-driver.json';v=json.loads(partial.read_bytes());need(v['full_abi_correctness_calls']==20480 and len(v['observations'])==88 and not (H/'benchmark/report.json').exists(),'preserve initial harness refusal')
print(json.dumps({'status':'INDEPENDENT_PERSISTED_MIXED_NATIVE_REPEAT_READBACK_PASS','identity_checks':checks,'actual_runs':reports,'old_unchanged_checker_refusals':len(old),'initial_partial_actual_driver_sha256':h(partial),'initial_partial_actual_abi_calls':v['full_abi_correctness_calls'],'initial_outer_status':'REFUSED checksum string vs int exact receipt comparison; no qualification summary','no_mutants_executed':True,'native_B3':False,'production':False},sort_keys=True,indent=2))
