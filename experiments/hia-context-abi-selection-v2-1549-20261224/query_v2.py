"""Independent read-only textual query, physical pressure mapping explicitly required."""
import argparse,hmac,json
from pathlib import Path
from manifest_v2 import load_manifest,limbs
def lookup(m,target,family,operation,args,result,contract=None,logical_arity=None,selected=None):
 zero={'route_id':0,'ordinary_admission':False,'installed':False}
 rows=[r for r in m['rows'] if (r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape'])==(target,family,operation,args,result)]
 if len(rows)!=1:return dict(zero,status='REFUSED_UNKNOWN_EXACT_PHYSICAL_SHAPE')
 r=rows[0]
 if family=='stack_pressure':
  if logical_arity!=r['logical_arity'] or selected!=r['selected_physical_indices']:return dict(zero,status='REFUSED_LOGICAL_ARITY_OR_SELECTED_PHYSICAL_MAPPING')
 elif logical_arity is not None or selected is not None:return dict(zero,status='REFUSED_UNLISTED_V1_PRESSURE_METADATA')
 if contract is None:return dict(zero,status='DESCRIBE_ONLY_NOT_SELECTED',candidate=r)
 try:limbs(contract)
 except ValueError:return dict(zero,status='REFUSED_CONTRACT_SHA256')
 if not hmac.compare_digest(contract,r['contract_sha256']):return dict(zero,status='REFUSED_CONTRACT_SHA256')
 return dict(zero,status='EXACT_PRIOR_EVIDENCE_SELECTED_NOT_INVOCATION',route_id=r['id'],evidence=r)
def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,default=Path(__file__).with_name('manifest.json.gz'))
 for k in ('target','family','operation','args','result'):p.add_argument('--'+k,required=True)
 p.add_argument('--contract');p.add_argument('--logical-arity',type=int);p.add_argument('--selected');a=p.parse_args()
 selected=None if a.selected is None else [int(i) for i in a.selected.split(',')];o=lookup(load_manifest(a.manifest),a.target,a.family,a.operation,a.args.split(','),a.result,a.contract,a.logical_arity,selected);print(json.dumps(o,sort_keys=True,indent=2));return 2 if o['status'].startswith('REFUSED') else 0
if __name__=='__main__':raise SystemExit(main())
