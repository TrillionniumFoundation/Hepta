"""Frozen isolated static screening decision; no default/cold claim."""
import argparse,hashlib,json,math
from pathlib import Path
ORDER=('A','B','B','A','B','A','A','B');SCOPES=('compiler','exports')
EXPECTED={'compiler':32228,'exports':44125}
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def terminal(path,scope,index):
 if not (path/'terminal.json').is_file():return None
 t=read(path/'terminal.json');a=read(path/'arm.json');o=read(path/'owner.json')
 assert t['status']=='COMPLETE_STATIC_ONLY_ARM_AND_OWNER' and t['arm_sha256']==h(path/'arm.json') and t['owner_sha256']==h(path/'owner.json')
 assert o['status']=='OWNED_PROCESS_COMPLETED' and o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild']
 assert a['scope']==scope and a['index']==index and a['arm']==ORDER[index] and a['local_calls']==EXPECTED[scope] and a['host']==t['host']
 return a
def decision(root):
 results={}
 for scope in SCOPES:
  pairs=[]
  for i in (0,2,4,6):
   a=terminal(root/scope/f'arm-{i:02d}',scope,i);b=terminal(root/scope/f'arm-{i+1:02d}',scope,i+1)
   if a is None or b is None:pairs.append({'status':'INCONCLUSIVE_MISSING_TERMINAL_NO_RETRY','first_index':i});continue
   if a['host']!=b['host']:pairs.append({'status':'INCONCLUSIVE_HOST_TRANSITION_NO_RETRY','first_index':i});continue
   if (a['pins']!=b['pins'] or a['source_manifest_sha256']!=b['source_manifest_sha256'] or a['rows']!=b['rows']):
    pairs.append({'status':'REFUSED_EXACT_STATIC_QUALITY_MISMATCH_NO_SCORE','first_index':i});continue
   if a['arm']=='B':a,b=b,a
   aw=a['wall_ns']/1e9;bw=b['wall_ns']/1e9;ac=a['cpu_seconds'];bc=b['cpu_seconds']
   assert all(math.isfinite(v) and v>0 for v in (aw,bw,ac,bc))
   pairs.append({'status':'COMPLETE_EXACT_STATIC_PAIR','A_index':a['index'],'B_index':b['index'],'wall_savings_seconds':aw-bw,'wall_ratio':bw/aw,'cpu_ratio':bc/ac})
  complete=[p for p in pairs if p['status']=='COMPLETE_EXACT_STATIC_PAIR']
  failed=any(p['wall_savings_seconds']<1 for p in complete) or any(p['status'].startswith('REFUSED') for p in pairs)
  if len(complete)==4:
   w=math.exp(sum(math.log(p['wall_ratio']) for p in complete)/4);c=math.exp(sum(math.log(p['cpu_ratio']) for p in complete)/4)
   status='PASS' if not failed and w<=.95 and c<=.95 else 'FAIL'
  else:
   w=c=None;status='FAIL_ALREADY_CONJUNCTION_IMPOSSIBLE' if failed else 'INCONCLUSIVE'
  results[scope]={'status':status,'pairs':pairs,'geometric_wall_ratio':w,'geometric_cpu_ratio':c}
 return {'status':'BOTH_ISOLATED_STATIC_SCOPES_PASS_SCREENING_ONLY' if all(x['status']=='PASS' for x in results.values()) else 'NO_PERFORMANCE_ADOPTION','scopes':results,'no_default_or_cold_admission':True,'full_reference_owner_and_matching_cold_required_separately':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 with a.output.open('x') as f:json.dump(decision(a.root),f,sort_keys=True,indent=2);f.write('\n')
