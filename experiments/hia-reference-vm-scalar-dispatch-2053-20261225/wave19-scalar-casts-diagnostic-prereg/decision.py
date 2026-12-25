"""Descriptive diagnostic only. No current admission, adoption, or causal inference."""
import argparse,hashlib,json
from pathlib import Path
ORDER=('A','B','B','A')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def terminal(p,index):
 if not (p/'terminal.json').is_file():return None
 t=read(p/'terminal.json');a=read(p/'arm.json');o=read(p/'owner.json')
 assert t['status']=='COMPLETE_SCOPED_WORKER_DIAGNOSTIC_AND_OWNER' and t['arm_sha256']==h(p/'arm.json') and t['owner_sha256']==h(p/'owner.json')
 assert o['status']=='OWNED_PROCESS_COMPLETED' and o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild']
 assert a['index']==index and a['arm']==ORDER[index] and a['host']==t['host'] and a['original_max_workers']==2 and a['original_single_archive_lane']
 assert a['source_manifest_sha256']==('e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c' if a['arm']=='A' else '0b730d9af7ba2bed222d7734d24093a7bdbc88fbb94875caf8ecaa3a3f869d11')
 return a
def decision(root):
 rows=[]
 for i in (0,2):
  a=terminal(root/f'arm-{i:02d}',i);b=terminal(root/f'arm-{i+1:02d}',i+1)
  if a is None or b is None:rows.append({'status':'INCONCLUSIVE_MISSING_TERMINAL_NO_RETRY','pair':i});continue
  if a['host']!=b['host']:rows.append({'status':'INCONCLUSIVE_HOST_TRANSITION_NO_RETRY','pair':i});continue
  if a['arm']=='B':a,b=b,a
  assert a['reference_raw_sha256']==b['reference_raw_sha256']
  assert a['pins']==b['pins'] # only exact common code/input/script pins, not source manifest.
  stages={}
  for stage in ('reference','two_worker'):
   wall=stage+'_wall_ns' if stage=='reference' else 'two_worker_archive_wall_ns'
   cpu=stage+'_cpu_seconds_components'
   stages[stage]={'historical_wall_ns':a[wall],'current_wall_ns':b[wall],'current_minus_historical_wall_ns':b[wall]-a[wall],
    'historical_cpu_seconds_components':a[cpu],'current_cpu_seconds_components':b[cpu],
    'current_minus_historical_cpu_seconds_components':[y-x for x,y in zip(a[cpu],b[cpu])]}
  labels={}
  for label in ('original','modified'):
   x=a['labels'][label];y=b['labels'][label]
   assert x['original_checks']==y['original_checks'] and x['binary_manifest_exact'] and y['binary_manifest_exact']
   assert x['binary_bytes']==y['binary_bytes'] and x['binary_file_count']==y['binary_file_count']
   fields=('worker_ns','body_ns','post_exit_archive_lag_ns','native_receipt_occurrences','native_receipt_sum_ns','native_receipt_wall_sum_ns')
   labels[label]={f:{'historical':x[f],'current':y[f],'current_minus_historical':y[f]-x[f]} for f in fields}
  rows.append({'status':'COMPLETE_EXACT_SCOPED_PAIR','historical_index':a['index'],'current_index':b['index'],'stages':stages,'labels':labels,'same_host':a['host']})
 exact=[x for x in rows if x['status']=='COMPLETE_EXACT_SCOPED_PAIR']
 return {'status':'COMPLETE_DESCRIPTIVE_DIAGNOSTIC' if len(exact)==2 else 'INCONCLUSIVE_DIAGNOSTIC','pairs':rows,'no_current_cold_admission':True,'no_causal_or_performance_adoption_claim':True,'no_pooling_or_retry':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 with a.output.open('x') as f:json.dump(decision(a.root),f,sort_keys=True,indent=2);f.write('\n')
