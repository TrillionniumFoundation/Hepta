"""Independent persisted artifact identity readback across two complete native runs."""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
h=lambda p:sha(p.read_bytes())
wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(x,m):
 if not x:raise ValueError(m)
roots=[(H/'output',H/'benchmark'),(H/'output-repeat',H/'benchmark-repeat')];n=0;reports=[]
for g,b in roots:
 q=json.loads((g/'generate.json').read_bytes());p=json.loads((g/'proof.json').read_bytes());r=json.loads((b/'report.json').read_bytes())
 need(h(H/'encode.hepta')==q['encoder_source_sha256'] and h(g/'encoder.o')==q['encoder_object_sha256'] and h(g/'encoder.so')==q['encoder_linked_sha256'] and h(g/'native-record-observations.json')==q['record_observations_sha256'],'native encoder custody');n+=4
 for k,v in q['target_rows'].items():
  for ext,key in [('.hepta','source_sha256'),('.core.json','core_sha256'),('.packet','packet_sha256'),('.text','text_sha256'),('.o','object_sha256')]:need(h(g/(k+ext))==v[key],'native generated '+k+ext);n+=1
  lab='native_hia_leaf' if k=='parity' else k;z=r['native_target_artifacts'][k];need(h(b/(lab+'.o'))==v['object_sha256']==z['object_sha256'] and h(b/(lab+'.so'))==z['linked_sha256'] and z['live_before']==z['live_after']==v['text_sha256'],'target linked/mapped bytes custody');n+=2
  for obs in p['objects'][k]['queries']:need(h(g/(k+'-'+obs['name']+'.smt2'))==obs['sha256'],'query identity');n+=1
 for obs in p['controls']:
  if 'proof' in obs:
   for z in obs['proof']['queries']:need(h(g/(obs['case']+'-'+z['name']+'.smt2'))==z['sha256'],'negative query identity');n+=1
 for k,v in r['comparison_artifacts'].items():
  need(h(b/(k+'.o'))==v['object_sha256'] and h(b/(k+'.so'))==v['linked_sha256'],'all exact same-ABI comparison artifacts');n+=2
 for k,v in r['comparison_corpus'].items():need(h(b/(k+'.bin'))==v['sha256'],'corpus');n+=1
 for k,v in r['finite_extra_variants'].items():need(h(b/(k+'-actual.json'))==v['records_sha256'],'extra actual ABI records');n+=1
 need(h(g/'generate.json')==r['generate_sha256'] and h(g/'proof.json')==r['proof_sha256'] and h(b/'driver')==r['driver_sha256'] and h(H/'abi3.S')==r['observer_source_sha256'] and h(H/'driver.cpp')==r['driver_source_sha256'],'actual evidence chain');n+=5
 need(json.loads((b/'actual-driver.json').read_bytes())==r['timing_observations'],'raw actual driver observations');n+=1
 reports.append({'generate_sha256':h(g/'generate.json'),'proof_sha256':h(g/'proof.json'),'actual_report_sha256':h(b/'report.json'),'native_record_calls':q['native_record_calls'],'native_record_refusals':q['native_refusals'],'abi_correctness_calls':r['actual_full_abi_correctness_calls'],'timed_calls':r['timed_calls']})
need(reports[0]['generate_sha256']==reports[1]['generate_sha256'] and reports[0]['proof_sha256']==reports[1]['proof_sha256'],'complete repeated native and proof bytes identical')
need(all(not v['ok'] for v in json.loads((roots[0][0]/'old-checker-refusals.json').read_bytes())),'original checkers still refuse')
print(json.dumps({'status':'INDEPENDENT_PERSISTED_TWO_ACTUAL_RUN_READBACK_PASS','identity_checks':n,'actual_runs':reports,'old_checkers_all_refused':True,'whole_ISA_proved':False,'production':False},indent=2,sort_keys=True))
