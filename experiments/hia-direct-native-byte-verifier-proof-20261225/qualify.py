"""Direct existing full immutable-byte verifier on actual native author bytes, no authority bypass."""
from pathlib import Path
import gzip,hashlib,json,sys,copy
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent;R=ROOT/'hia-wave33-operation-envelope-joint/source';sys.path.insert(0,str(R));from hepta import hia_program as hp;from hepta.hia_program import verify_program,HIAProgramRejected;from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding;from hepta.hia_author_constant_fold_native import fold_authoring_constants_native;from hepta.hia_agent_assembly import render_assembly;from tools import generate_hia_selfhost as gen
h=lambda b:hashlib.sha256(b).hexdigest();norm=lambda x:json.loads(json.dumps(x,sort_keys=True));source=ROOT/'hia-wave35-independent-native-core-byte-recomposition/ACTUAL-NATIVE-FRAGMENTS-RECOMPOSED-CORE.json.gz';raw=gzip.decompress(source.read_bytes());assert h(raw)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95';original=verify_program(json.loads(raw));counts={'snapshot':0,'structure':0,'primitive':0,'function_verify':0};saved={k:getattr(hp,n) for k,n in [('snapshot','_bounded_detached_snapshot'),('structure','_structure'),('primitive','_primitive_structure'),('function_verify','_verify_function')]}
def observer(k):
 def call(*a,**kw):counts[k]+=1;return saved[k](*a,**kw)
 return call
# Exactly existing public byte path; the original full verification is observed,
# not replaced. No VerifiedProgram object is constructed manually.
with patch.multiple(hp,_bounded_detached_snapshot=observer('snapshot'),_structure=observer('structure'),_primitive_structure=observer('primitive'),_verify_function=observer('function_verify')):
 direct=verify_program(raw)
assert direct.canonical_bytes==original.canonical_bytes and direct.sha256=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463' and counts=={'snapshot':0,'structure':1,'primitive':1,'function_verify':126},counts
# Exact native downstream on fully verified direct byte result; decode only the
# already verified canonical representation for the existing static owner API.
prior=ROOT/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz';old=json.loads(gzip.decompress(prior.read_bytes()))['actual_legacy_seven'];m=json.loads((ROOT/'hia-wave17-author-helper-selections/selection-map.json').read_bytes())['selections'];pins={k:(Path(m[k]['manifest']),m[k]['manifest_sha256']) for k in ('liveness','forward','fold')};assert all(h(p.read_bytes())==digest for p,digest in pins.values());sent=[]
def forbid(*a,**kw):sent.append('hosted optimizer');raise AssertionError(sent[-1])
with patch.multiple(gen,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
 compact,lr,fr=compact_authoring_cfg_native_forwarding(direct.as_dict(),liveness_manifest=pins['liveness'][0],liveness_manifest_sha256=pins['liveness'][1],forward_manifest=pins['forward'][0],forward_manifest_sha256=pins['forward'][1]);folded,cr=fold_authoring_constants_native(compact,manifest=pins['fold'][0],manifest_sha256=pins['fold'][1])
assert not sent and norm(lr)==old['liveness_receipts'] and norm(fr)==old['forward_receipt'] and norm(cr)==old['fold_receipt'];final=verify_program(folded);assembly=render_assembly(folded).encode();assert final.sha256=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e' and h(assembly)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
# Direct byte boundary retains strict wire and semantic rejection behavior.
def rejection(x):
 try:verify_program(x)
 except HIAProgramRejected as exc:return {'code':exc.code,'message':str(exc)}
 else:raise AssertionError('invalid control unexpectedly admitted')
ctrl=[]
for label,x in [('invalid-utf8',b'\xff'+raw),('duplicate-root-key',raw.replace(b'{"schema":',b'{"module":"ambiguous","schema":',1)),('depth-budget',b'['*(hp.MAX_DEPTH+2)+b'0'+b']'*(hp.MAX_DEPTH+2)),('byte-budget',b' '+b' '*(hp.MAX_BYTES))]:
 ctrl.append({'label':label,'input_bytes':len(x),'input_sha256':h(x),'direct_byte_refusal':rejection(x)})
base=json.loads(raw);cases=[]
a=copy.deepcopy(base);a['functions'][0]['entry']='missing_block';cases.append(('bad-entry',a));b=copy.deepcopy(base);b['functions'][0]['returns']=['bool'];cases.append(('return-type-mismatch',b));c=copy.deepcopy(base);c['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='bool';cases.append(('typed-op-mismatch',c))
for label,x in cases:
 b=json.dumps(x,separators=(',',':'),ensure_ascii=True).encode();rb=rejection(b);rd=rejection(x);assert rb==rd;ctrl.append({'label':label,'input_bytes':len(b),'input_sha256':h(b),'direct_byte_refusal':rb,'original_caller_dict_refusal_exact':True})
report={'status':'PASS_ACTUAL_DIRECT_EXISTING_FULL_BYTE_VERIFIER_AND_NATIVE_DOWNSTREAM','actual_original_native_raw_sha256':h(raw),'actual_direct_verified_canonical_core_sha256':direct.sha256,'original_dict_verifier_bytes_exact':True,'actual_original_full_verifier_observed_calls':counts,'all_original_downstream_receipts_exact':True,'actual_final_core_sha256':final.sha256,'actual_final_assembly_sha256':h(assembly),'controls':ctrl,'hosted_optimizer_fallback_calls':sent,'no_manual_verified_program_construction':True,'default_changed':False,'matching_current_cold':False,'generated_program_execution':False};b=json.dumps(report,sort_keys=True,indent=2).encode();(W/'REPORT.json').write_bytes(b+b'\n');print('PASS',h(b),counts,len(ctrl))
