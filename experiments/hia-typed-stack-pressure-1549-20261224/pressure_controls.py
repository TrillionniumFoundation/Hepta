"""Independent paired-filler control audit of actual qualified fixture inputs."""
import argparse,gzip,hashlib,json,struct
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def check(output):
 output=Path(output);raw=gzip.decompress((output/'PUBLIC_REPORT.json.gz').read_bytes());r=json.loads(raw)
 assert r['status']=='ACTUAL_DETACHED_TYPED_STACK_PRESSURE_FP_ABI_ADAPTER_PASS'
 result={}
 for name,e in sorted(r['reports'].items()):
  b=(output/(name+'.bin')).read_bytes();assert len(b)==e['fixture']['bytes'] and sha(b)==e['fixture']['sha256'] and b[:8]==b'HIASTK11'
  count=struct.unpack_from('<Q',b,8)[0];rows=list(struct.iter_unpack('<12Q',b[16:]));assert len(rows)==count==512
  selected=e['physical_pressure']['selected_indices'];arity=e['physical_pressure']['physical_arity'];filler=[i for i in range(arity) if i not in selected];changes=0
  for a,c in zip(rows[::2],rows[1::2]):
   assert all(a[i]==c[i] for i in selected) and a[11]==c[11]
   assert all(a[i]!=c[i] for i in filler)
   changes+=len(filler)
  assert all(v['checked_guest_exit']==0 and v['actual_typed_C_calls']>=count and v['actual_ABI_probe_calls']>0 for v in e['targets'].values())
  result[name]={'fixture':e['fixture'],'selected_indices':selected,'ignored_distinct_indices':filler,'paired_equal_semantic_inputs_and_outputs':count//2,'different_physical_filler_words':changes,'both_targets_actual_qualified':True}
 return {'status':'ACTUAL_FIXTURE_PAIRED_FILLER_CONTROL_INDEPENDENT_PASS','terminal_report_sha256':sha(raw),'profiles':result,'total_paired_rows':sum(x['paired_equal_semantic_inputs_and_outputs'] for x in result.values()),'total_changed_filler_words':sum(x['different_physical_filler_words'] for x in result.values()),'scope':'existing actual qualified source fixture content only; no new target execution'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(check(a.output),sort_keys=True,indent=2))
