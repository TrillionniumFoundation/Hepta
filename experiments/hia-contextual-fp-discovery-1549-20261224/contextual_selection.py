#!/usr/bin/env python3
"""Explicit source-only contextual HIA FP evidence discovery.

No ordinary catalog registration, tool call, machine execution, runtime
selection, installation, permission or authority. This script only
revalidates immutable public repository source/evidence and recommends a
bounded candidate for an agent/human to review.
"""
import argparse,gzip,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PURE='d5bb880f08a168c916cda32fc13ca75b53c87d59';PURE_TREE='e46d4049801cd81cf29ffee035981b868161f5a7';PD='experiments/hia-binary64-coalesced-1549-20261224/'
HW='50628372693b973120ddbd1ca3f2a7972aadce90';HW_TREE='dde2ea4714aace715254340c5df1cda78b00e7cc';HD='experiments/hia-binary64-mixed-hardware-packet-1549-20261224/'
MANIFEST_SCHEMA='hepta.hia.experimental.contextual-fp-selection.v1';REQUEST_SCHEMA='hepta.hia.experimental.contextual-fp-selection-request.v1';RESULT_SCHEMA='hepta.hia.experimental.contextual-fp-selection-result.v1'
PURE_ID='pure-bit-core-1549.v1';HW_ID='fixed-mixed-hardware-packet-1549.v1'
PROFILE='explicit-source-review-only.v1'
MANIFEST_SHA='68091c45b70f5261245bc8f4057d5da209949700df0159c13732e3391a412ca5'
OP='binary64_mixed_bits'
SHAPES={
 'binary64_add_bits':('a+b',2),
 'binary64_sub_bits':('a-b',2),
 'binary64_mul_bits':('a*b',2),
 'binary64_div_bits':('a/b',2),
 'binary64_sqrt_bits':('sqrt(a)',1),
 OP:('sqrt(abs(((a*b+c)-a)/b))',3)}
SEMANTICS={'number_encoding':'IEEE754-binary64-raw-u64','rounding':'RNE','nan':'canonical-positive-qNaN-0x7ff8000000000000','signed_zero':'preserve-ieee','subnormal':'gradual','fma':False,'exception_flags':'not-exposed','caller_fp_environment':'preserve-exactly'}
TARGETS=('source-only','linux-x86_64-native-diagnostic','linux-aarch64-object-only','linux-aarch64-qemu-guest-diagnostic')
OBJECTIVES=('portable-source','qualified-correctness-review','measured-mixed-performance-review')
FIELDS={'schema','manifest_sha256','profile','operation','shape','raw_argument_count','raw_result_count','semantics','target_scope','objective','allow_fixed_hardware_candidate'}
def require(ok,why):
 if not ok:raise ValueError(why)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def get(root,commit,path):return git(root,'show',commit+':'+path)
def exact(raw,sha,label):
 require(pin(raw)['sha256']==sha,'immutable pin differs: '+label);return raw
def op_descriptor(name):
 shape,argc=SHAPES[name]
 return {'export':name,'exact_shape':shape,'raw_argument_count':argc,'raw_result_count':1,'argument_types':['u64']*argc,'result_types':['u64']}
def evidence_file(commit,path,raw,compression='none',raw_bytes=None):
 v={'commit':commit,'path':path,'stored':pin(raw),'compression':compression}
 if raw_bytes is not None:v['uncompressed']=pin(raw_bytes)
 return v
def archive_check(raw,report,label):
 require(pin(raw)==report['actual_archive'],'exact archive hash differs '+label)
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  require({n:pin(z.read(n)) for n in z.namelist()}==report['artifact_members'],'exact archive members differ '+label)
 return {'archive':pin(raw),'members':report['artifact_members']}
def generate(root):
 root=root.resolve(strict=True)
 require(git(root,'rev-parse','HEAD').decode().strip()==CORE and git(root,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(root,'status','--short'),'exact clean #1549 stock source required')
 for commit,tree in ((PURE,PURE_TREE),(HW,HW_TREE)):
  require(git(root,'rev-parse',commit+'^{tree}').decode().strip()==tree,'immutable evidence commit/tree differs')
 psrc=exact(get(root,PURE,PD+'binary64_coalesced.hepta'),'f97774b16b2d2f56424748ce29130ebdd702f1acb622ebf6daac5c878bf37aef','pure source')
 hsrc=exact(get(root,HW,HD+'mixed_emit.hepta'),'750f298d75a4fc33b6248d03bfa4ee9814d821384aebf96673473c03090efe78','hardware emitter source')
 praw=exact(get(root,PURE,PD+'ACTUAL_COALESCED_BENCHMARK.json'),'6c2a833f9d12775cc3c5db7ceac529cdf7895b37e319500ecffb37acbb436c97','pure actual report');pr=json.loads(praw)
 hstored=get(root,HW,HD+'ACTUAL_MIXED_REPORT.json.gz');hraw=exact(gzip.decompress(hstored),'6913231da62218b9945fdea57e5a60829f9d86ed0a3e0169fd8770acb3962078','hardware actual x64 report');hr=json.loads(hraw)
 graw=exact(get(root,HW,HD+'ACTUAL_A64_GUEST.json'),'05035c06125e1b13870050cc7df40cb9c2fd5296ef7779d8fca3ce37fba554dc','hardware actual guest report');gr=json.loads(graw)
 proofstored=get(root,HW,HD+'ACTUAL_PROOF.json.gz');proofraw=exact(gzip.decompress(proofstored),'2204c06ee68329744216bbb665b05bbe8010c1d84ee8c48d2fde6c6415a7bf07','hardware proof report');proof=json.loads(proofraw)
 require(pr['status']=='ACTUAL_COALESCED_PRIOR_SCALAR_AND_MIXED_NATIVE_CORRECTNESS_AND_PAIRED_BENCHMARK_PASS' and hr['status']=='ACTUAL_MIXED_HARDWARE_PACKET_SOURCE_X64_ABI_AND_BALANCED_BENCHMARK_PASS' and gr['status']=='ACTUAL_AARCH64_GUEST_MIXED_HIA_PACKET_AND_TRIPLE_ABI_PASS','prior actual terminal status differs')
 require(pr['actual_source']==pin(psrc) and hr['actual_source']==gr['actual_source']==pin(hsrc) and hr['actual_prior_report']==pin(praw) and gr['actual_prior_x64_mixed_report']==pin(hraw) and pr['actual_fixture']==hr['actual_fixture']==gr['actual_exact_fixture'] and hr['actual_proof_report']==pin(proofraw),'exact source/report/fixture cross-binding differs')
 require(pr['actual_prior_scalar_calls_total']==1447002 and pr['actual_mixed_correctness_calls_per_arm']==88061 and len(pr['actual_benchmark_samples'])==36 and hr['actual_mixed_correctness_per_all_six_arms']==88061 and len(hr['actual_benchmark_samples'])==72 and gr['actual_guest_mixed_total']==96419 and gr['actual_guest_exit']==0 and gr['physical_device_execution'] is False,'exact actual scope counts differ')
 require(pr['typed_FP_ABI'] is False and hr['typed_FP_admission'] is False and gr['typed_FP_admission'] is False and hr['production_or_owner_authority'] is False and gr['production_or_owner_authority'] is False and len(proof['actual_UNSAT_queries'])==12 and all(v['actual']=='unsat' for v in proof['actual_UNSAT_queries']),'exact claimed admission/proof scope differs')
 require(hr['actual_prior_unscoped_references_preserved']=={k:pr['actual_image_pins'][v] for k,v in [('PureHIA','binary64_coalesced.x86_64.so'),('Rust','reference_rust.so'),('CXX','reference_cpp.so')]},'same prior benchmark images differ')
 pzip=get(root,PURE,PD+'MACHINE_ARTIFACTS.zip');hzip=get(root,HW,HD+'MACHINE_ARTIFACTS.zip')
 pa=archive_check(pzip,pr,'pure');ha=archive_check(hzip,hr,'hardware')
 # Actual read-only stock parser identity validation; no emit/execute.
 sys.path.insert(0,str(root))
 from hepta.hia_agent_assembly import assemble_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();pc=assemble_program(psrc);hc=assemble_program(hsrc)
 require(pin(pc.canonical_bytes)==pr['actual_verified_core'] and pin(hc.canonical_bytes)==hr['actual_verified_core'] and set(pc.as_dict()['exports'])==set(SHAPES) and set(hc.as_dict()['exports'])=={'mixed_units','mixed_unit'},'actual stock parse/verify or export identity differs')
 admission={}
 for typ in ('u64','f32','f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:c=assemble_program(src)
  except ValueError as e:require(typ!='u64' and 'E_HIA_TYPE' in str(e),'ordinary type refusal drift');admission[typ]={'accepted':False,'diagnostic':'E_HIA_TYPE'}
  else:require(typ=='u64','ordinary typed FP unexpectedly admitted');admission[typ]={'accepted':True,'core':pin(c.canonical_bytes)}
 _require_source_scope();require(not git(root,'status','--short'),'source changed during read-only validation')
 pure_perf={c:{'median_process_CPU_ns_per_mixed_call':v['median_process_cpu_ns_per_mixed_call'],'median_paired_pure_over_reference_ratio':v['median_HIA_over_reference_ratio']} for c,v in pr['actual_paired_performance'].items()}
 hw_perf={c:{'median_process_CPU_ns_per_mixed_call':v['actual_median_CPU_ns_per_mixed_call'],'median_paired_packet_over_arm_ratio':v['actual_median_paired_packet_over_arm_ratio']} for c,v in hr['actual_paired_performance'].items()}
 require(set(hw_perf)==set(pure_perf)=={'normal','wide'} and all(v['median_paired_packet_over_arm_ratio']['PureHIA']<1 and v['median_paired_packet_over_arm_ratio']['Rust']>1 and v['median_paired_packet_over_arm_ratio']['CXX']>1 and v['median_paired_packet_over_arm_ratio']['ScopedRust']<1 and v['median_paired_packet_over_arm_ratio']['ScopedCXX']<1 for v in hw_perf.values()),'actual performance decision premise differs')
 return {
  'schema':MANIFEST_SCHEMA,'profile':PROFILE,'source_only':True,'execution_authority':'none','ordinary_registry_projection':False,'installed_MCP_tool':False,'production_selection':False,'ordinary_typed_FP_admission':admission,
  'exact_stock_source':{'commit':CORE,'tree':TREE,'actual_original_parser_verified_both_candidate_sources':True},
  'semantics':SEMANTICS,'operations':{k:op_descriptor(k) for k in SHAPES},'target_scopes':list(TARGETS),'objectives':list(OBJECTIVES),
  'candidates':{
   PURE_ID:{'source_kind':'ordinary HIA v8 pure-integer bitpattern source','source':evidence_file(PURE,PD+'binary64_coalesced.hepta',psrc),'core':pin(pc.canonical_bytes),'evidence_commit_tree':PURE_TREE,'operation_exports':list(SHAPES),'machine_authoring':'stock direct integer backend; exact prior function bodies; no FP opcode','fp_environment':'no FP instruction or FP state write in HIA arithmetic; preserve caller state','raw_abi':{'x86_64':'SysV LP64 integer u64 arguments and result (unary/binary/triple as operation descriptor)','aarch64':'AAPCS64 integer u64 object exports; object emission only in this coalesced artifact'},
    'target_evidence':{'source-only':{'status':'actual_original_stock_parser_core_verified'},'linux-x86_64-native-diagnostic':{'status':'actual_native_rows','scalar_calls':1447002,'mixed_rows':88061,'mixed_vm':pr['actual_mixed_vm_calls'],'full_linked_text_pre_post':pr['actual_loaded_entire_text_pre_post']},'linux-aarch64-object-only':{'status':'direct_object_emitted_not_coalesced_guest_executed','text':pr['actual_direct_a64_object_only']['text']}},
    'actual_report':evidence_file(PURE,PD+'ACTUAL_COALESCED_BENCHMARK.json',praw),'machine_archive':{**evidence_file(PURE,PD+'MACHINE_ARTIFACTS.zip',pzip),**pa},'negative_performance_original':{'target_scope':'linux-x86_64-native-diagnostic','workload':SHAPES[OP][0],'actual_samples':36,'corpora':pure_perf},'limitation':'No coalesced A64 guest execution in this artifact; individual historical operations are separately scoped and not combined here. No typed FP, no generic FP lowering.'},
   HW_ID:{'source_kind':'ordinary HIA v8 fixed packet emitter (NOT ordinary hardware-FP program syntax)','source':evidence_file(HW,HD+'mixed_emit.hepta',hsrc),'core':pin(hc.canonical_bytes),'evidence_commit_tree':HW_TREE,'operation_exports':[OP],'emitter_exports':['mixed_units','mixed_unit'],'machine_authoring':'explicit fixed two-target packet units; independent exact byte decoder; no dynamic arbitrary opcodes','fp_environment':'one private scope RNE; exact MXCSR or FPCR/FPSR save/restore, no exposed flags; final canonical NaN','raw_abi':{'x86_64':hr['actual_decoded_packets']['x86_64']['abi'],'aarch64':hr['actual_decoded_packets']['aarch64']['abi']},
    'target_evidence':{'source-only':{'status':'actual_original_stock_parser_verified_only_emitter_source'},'linux-x86_64-native-diagnostic':{'status':'actual_native_rows_and_ABI','mixed_rows':88061,'extra_mode_canaries':10746,'actual_mxcsr_supported_modes':hr['actual_x64_modes'],'packet_text':hr['actual_x64_packet_loaded_text_pre_post'],'required_observable_conditions':['x86-64 SSE2 scalar FP','valid SysV integer ABI/caller environment','private RNE scope and exact restore']},'linux-aarch64-object-only':{'status':'direct_finite_packet_object_emitted','object':hr['actual_A64_packet_object_only']},'linux-aarch64-qemu-guest-diagnostic':{'status':'actual_emulated_guest_rows_and_ABI_not_physical_device','mixed_rows':gr['actual_guest_mixed_base_calls'],'extra_mode_canaries':gr['actual_guest_mixed_canary_calls'],'actual_modes':gr['actual_guest_modes'],'packet_text':gr['actual_consumer_static_link_binding']['linked_text'],'required_observable_conditions':['AArch64 scalar FP access enabled','valid AAPCS64 integer ABI/caller environment','effective FPCR/FPSR private scope and restoration','QEMU guest diagnostic only']}},
    'actual_x64_report':evidence_file(HW,HD+'ACTUAL_MIXED_REPORT.json.gz',hstored,'gzip',hraw),'actual_A64_guest_report':evidence_file(HW,HD+'ACTUAL_A64_GUEST.json',graw),'actual_proof_report':evidence_file(HW,HD+'ACTUAL_PROOF.json.gz',proofstored,'gzip',proofraw),'actual_proof_count':12,'proof_scope':'conditional exact decoded fixed dataflow/FP interface and selector, not universal ISA/FP exception/security proof','machine_archive':{**evidence_file(HW,HD+'MACHINE_ARTIFACTS.zip',hzip),**ha},'measured_performance':{'target_scope':'linux-x86_64-native-diagnostic','workload':SHAPES[OP][0],'actual_samples':72,'corpora':hw_perf,'matched_scope_refs':['PureHIA','ScopedRust','ScopedCXX'],'unscoped_refs_preserved':['Rust','CXX'],'no_A64_performance_measurement':True},'limitation':'Exactly one fixed three-input mixed shape, not arbitrary f64 program, scalar opcode selection or production backend. Actual guest is not physical ARM. No guaranteed faster than unscoped Rust/C++ or on other hosts.'}},
  'selection_policy':{'all_requests_require_exact_manifest_sha256':True,'shape_and_raw_abi_must_match_exactly':True,'semantic_requirements_must_match_exactly':True,'hardware_candidate_requires_explicit_opt_in':True,'portable_source_preference':PURE_ID,'correctness_preference':'pure if exact requested evidence is present; otherwise hardware only exact mixed and explicit opt-in','performance_preference':'hardware only on exact measured x64 mixed workload with explicit opt-in; no performance recommendation for unmeasured target or scalar operation','never_assume_target_scope_from_device_name':True,'always_review_only_not_runtime_dispatch':True}}
def validate_manifest(root,raw):
 expected=wire(generate(root));require(pin(expected)['sha256']==MANIFEST_SHA and raw==expected,'manifest bytes not exact immutable-derived canonical source-only artifact');return json.loads(raw)
def refusal(code,detail):
 return {'schema':RESULT_SCHEMA,'status':'refused','code':code,'detail':detail,'execution_authority':'none','installed_MCP_tool':False,'production_selection':False}
def discover(manifest_raw,request):
 # Expect only validated generated manifest bytes; no arbitrary policy
 # extensions. This pure selector never reads environment/tool state.
 if type(manifest_raw) is not bytes or pin(manifest_raw)['sha256']!=MANIFEST_SHA:return refusal('E_MANIFEST_PIN','manifest bytes are not the exact reviewed immutable artifact')
 try:m=json.loads(manifest_raw)
 except (ValueError,TypeError):return refusal('E_MANIFEST_FORMAT','invalid manifest JSON')
 if type(m) is not dict or m.get('schema')!=MANIFEST_SCHEMA or m.get('profile')!=PROFILE or m.get('source_only') is not True or m.get('execution_authority')!='none' or m.get('ordinary_registry_projection') is not False or m.get('installed_MCP_tool') is not False or m.get('production_selection') is not False:return refusal('E_MANIFEST_SCOPE','wrong source-only manifest scope')
 if type(request) is not dict or set(request)!=FIELDS or request.get('schema')!=REQUEST_SCHEMA:return refusal('E_REQUEST_SCHEMA','exact versioned request fields required')
 if request['manifest_sha256']!=pin(manifest_raw)['sha256']:return refusal('E_MANIFEST_PIN','request must pin exact canonical manifest bytes')
 if request['profile']!=PROFILE:return refusal('E_PROFILE','explicit source review only profile required')
 op=request['operation']
 if type(op) is not str or op not in SHAPES:return refusal('E_OPERATION','unreviewed operation')
 if request['shape']!=SHAPES[op][0]:return refusal('E_SHAPE','exact arithmetic dataflow required')
 if type(request['raw_argument_count']) is not int or request['raw_argument_count']!=SHAPES[op][1] or type(request['raw_result_count']) is not int or request['raw_result_count']!=1:return refusal('E_ABI','exact raw-u64 integer signature required')
 if request['semantics']!=SEMANTICS or type(request['semantics']) is not dict or type(request['semantics'].get('fma')) is not bool:return refusal('E_SEMANTICS','RNE/raw-u64/NaN/flags and no-FMA contract must match')
 target=request['target_scope'];objective=request['objective'];allow=request['allow_fixed_hardware_candidate']
 if type(target) is not str or target not in TARGETS:return refusal('E_TARGET_SCOPE','no evidence for requested target/physical device')
 if type(objective) is not str or objective not in OBJECTIVES:return refusal('E_OBJECTIVE','unreviewed discovery objective')
 if type(allow) is not bool:return refusal('E_OPT_IN','hardware opt-in must be explicit boolean')
 p=m['candidates'][PURE_ID];h=m['candidates'][HW_ID];pure_ok=op in p['operation_exports'] and target in p['target_evidence'];hw_ok=allow and op in h['operation_exports'] and target in h['target_evidence']
 if objective=='measured-mixed-performance-review':
  if target!='linux-x86_64-native-diagnostic' or op!=OP:return refusal('E_UNMEASURED_PERFORMANCE','no actual matched workload timing for requested target/operation')
  if not allow:return refusal('E_OPT_IN','explicit fixed hardware candidate opt-in required for measured recommendation')
  if not hw_ok:return refusal('E_NO_EXACT_EVIDENCE','exact hardware evidence unavailable')
  selected=HW_ID;reason='Same exact mixed shape and measured x64 matched-scope hardware packet, prior pure fallback hundreds-fold slower; unscoped Rust/C++ faster and retained.'
 elif objective=='portable-source':
  if not pure_ok:return refusal('E_NO_EXACT_PURE_SCOPE','coalesced pure source not qualified for requested guest execution scope')
  selected=PURE_ID;reason='Portable stock integer source, exact available requested source/object/native evidence; no timing guarantee.'
 elif pure_ok:
  selected=PURE_ID;reason='Exact pure bitpattern source with available requested correctness evidence; portable fallback.'
 elif hw_ok:
  selected=HW_ID;reason='Only exact opted-in mixed hardware packet has this guest correctness scope; no A64 performance claim.'
 else:return refusal('E_NO_EXACT_EVIDENCE','no candidate with exact requested scope/operation/opt-in')
 c=m['candidates'][selected];result={'schema':RESULT_SCHEMA,'status':'review_recommendation','candidate_id':selected,'reason':reason,'operation':op_descriptor(op),'source':c['source'],'core':c['core'],'target_scope':target,'target_evidence':c['target_evidence'][target],'semantics':SEMANTICS,'limitation':c['limitation'],'execution_authority':'none','installed_MCP_tool':False,'production_selection':False,'ordinary_typed_FP':False}
 if objective=='measured-mixed-performance-review':result['actual_measured_comparison']=c['measured_performance']
 return result
def parse_request(raw):
 if type(raw) is not bytes or not 0<len(raw)<=16384:raise ValueError('bounded nonempty request JSON required')
 def pairs(rows):
  out={}
  for k,v in rows:
   if k in out:raise ValueError('duplicate JSON key '+k)
   out[k]=v
  return out
 def constant(v):raise ValueError('nonfinite JSON constant '+v)
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',type=Path);g.add_argument('--check',type=Path);g.add_argument('--manifest',type=Path);p.add_argument('--request',type=Path);a=p.parse_args()
 if a.write:
  require(a.request is None and not a.write.exists(),'fresh write path only');b=wire(generate(a.hepta));require(pin(b)['sha256']==MANIFEST_SHA,'generated manifest pin differs');a.write.write_bytes(b);print(json.dumps({'status':'actual_read_only_source_manifest_generated','manifest':pin(b)},sort_keys=True))
 elif a.check:
  require(a.request is None,'check only');b=a.check.read_bytes();validate_manifest(a.hepta,b);print(json.dumps({'status':'actual_read_only_manifest_exact_validation_pass','manifest':pin(b)},sort_keys=True))
 else:
  require(a.request is not None,'explicit request JSON required');b=a.manifest.read_bytes();validate_manifest(a.hepta,b);require(a.request.stat().st_size<=16384,'bounded request JSON required');print(wire(discover(b,parse_request(a.request.read_bytes()))).decode(),end='')
if __name__=='__main__':main()
