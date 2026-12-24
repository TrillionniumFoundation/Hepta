"""Exact textual source-module/physical ABI evidence lookup only."""
import argparse,hmac,json
from pathlib import Path
from manifest import load_manifest,limbs,canonical
FIELDS=('abi_route_id','module_id','module_namespace','raw_core_sha256','stock_interface_sha256','public_exports','declared_import_references','semantic_source_parameters','semantic_source_returns','semantic_source_arity','logical_module_stock_target','physical_target_scope','physical_family','physical_argument_shapes','physical_result_shape','physical_arity','selected_physical_indices','abi_contract_sha256','runtime_source_candidate','runtime_actual_receipt_binding_sha256')
def exact_request(row):
 return {k:row[k] for k in FIELDS}|{'contract_sha256':row['contract_sha256']}
def lookup(m,q):
 zero={'route_id':0,'ordinary_admission':False,'installed':False,'execution_authority_granted':False,'native_import_resolution_qualified':False}
 if type(q) is not dict or type(q.get('abi_route_id')) is not int or type(q.get('module_id')) is not int:return dict(zero,status='REFUSED_EXACT_MODULE_ABI_REQUEST')
 hits=[r for r in m['rows'] if (r['id'],r['module_id'])==(q['abi_route_id'],q['module_id'])]
 if len(hits)!=1:return dict(zero,status='REFUSED_UNKNOWN_MODULE_ABI_PAIR')
 r=hits[0]
 if set(q)=={'abi_route_id','module_id'}:return dict(zero,status='DESCRIBE_ONLY_NOT_SELECTED',candidate=r,exact_query=exact_request(r))
 if set(q)!=set(FIELDS)|{'contract_sha256'}:return dict(zero,status='REFUSED_EXACT_MODULE_ABI_REQUEST')
 for k in FIELDS:
  if type(q[k]) is not type(r[k]) or canonical(q[k])!=canonical(r[k]):return dict(zero,status='REFUSED_SIGNATURE_SOURCE_TARGET_OR_REFERENCE_MISMATCH',field=k)
 try:limbs(q['contract_sha256'])
 except ValueError:return dict(zero,status='REFUSED_CONTRACT_SHA256')
 if not hmac.compare_digest(q['contract_sha256'],r['contract_sha256']):return dict(zero,status='REFUSED_CONTRACT_SHA256')
 module=m['modules'][r['module_id']-1]
 return dict(zero,status='EXACT_DETACHED_MODULE_AND_PHYSICAL_ABI_EVIDENCE_ONLY',route_id=r['id'],module_evidence=module,abi_reference=r)
def main():
 p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('--manifest',type=Path,default=Path(__file__).with_name('manifest.json.gz'));a=p.parse_args();x=lookup(load_manifest(a.manifest),json.loads(a.request.read_bytes()));print(json.dumps(x,sort_keys=True,indent=2));return 2 if x['status'].startswith('REFUSED') else 0
if __name__=='__main__':raise SystemExit(main())
