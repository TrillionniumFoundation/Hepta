"""Read-only query by exact semantic tuple and full content contract.
This is a finite evidence lookup, never a native invocation or ordinary admission."""
import argparse,hmac,json
from pathlib import Path
from manifest import load_manifest,limbs
def lookup(manifest,target,family,operation,args,result,contract=None):
 # Independent lookup by textual tuple, not by encoded key or HIA select code.
 matches=[r for r in manifest['rows'] if (r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape'])==(target,family,operation,args,result)]
 if len(matches)!=1:return {'status':'REFUSED_UNKNOWN_EXACT_PHYSICAL_SHAPE','route_id':0,'ordinary_admission':False,'installed':False}
 r=matches[0]
 if contract is None:return {'status':'DESCRIBE_ONLY_NOT_SELECTED','route_id':0,'candidate':r,'ordinary_admission':False,'installed':False}
 try:limbs(contract)
 except ValueError:return {'status':'REFUSED_CONTRACT_SHA256','route_id':0,'ordinary_admission':False,'installed':False}
 if not hmac.compare_digest(contract,r['contract_sha256']):return {'status':'REFUSED_CONTRACT_SHA256','route_id':0,'ordinary_admission':False,'installed':False}
 return {'status':'EXACT_PRIOR_EVIDENCE_SELECTED_NOT_INVOCATION','route_id':r['id'],'evidence':r,'ordinary_admission':False,'installed':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,default=Path(__file__).with_name('manifest.json.gz'))
 for k in ('target','family','operation','args','result'):p.add_argument('--'+k,required=True)
 p.add_argument('--contract');a=p.parse_args()
 o=lookup(load_manifest(a.manifest),a.target,a.family,a.operation,a.args.split(','),a.result,a.contract);print(json.dumps(o,sort_keys=True,indent=2));return 2 if o['status'].startswith('REFUSED') else 0
if __name__=='__main__':raise SystemExit(main())
