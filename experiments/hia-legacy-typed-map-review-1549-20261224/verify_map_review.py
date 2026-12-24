#!/usr/bin/env python3
"""Actual legacy #1406 original replay and explicit source-map projection audit."""
import argparse,copy,hashlib,json,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import legacy_typed_map as l
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--replay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 root=a.hepta.resolve(strict=True);rr=a.replay.resolve(strict=True);out=a.output.absolute();l.require(not out.exists() and not out.is_relative_to(root),'fresh external output only');typed,records=l.verify_original(root,a.z3_package)
 original_raw=l.git(root,'show',l.ORIG+':'+l.DIR+'local-observation.json');original=json.loads(original_raw);replay_raw=(rr/'report.json').read_bytes();replay=json.loads(replay_raw);observations=(rr/'actual-typed-observations.json').read_bytes()
 l.require(original['status']==replay['status']=='completed' and original['native_calls']==replay['native_calls']==82180 and original['pairs']==replay['pairs']==4109 and original['mode_canaries']==replay['mode_canaries'] and len(replay['mode_canaries'])==10 and original['controls']==replay['controls'] and len(replay['controls'])==22 and original['native_observation_sha256']==replay['native_observation_sha256']==l.pin(observations)['sha256'],'actual unmodified original replay differs')
 l.require(replay['source']['head']==l.CORE and replay['source']['tree']==l.TREE and replay['authority']=='DENY_ALL' and replay['standard_fp_abi_or_core_admitted'] is False and replay['standard_registry_promoted'] is False and replay['all_actual_native_match_vm'] and replay['mxcsr_all_restored'],'original replay authority or actual result differs')
 for i,(old,new) in enumerate(zip(original['cases'],replay['cases'])):
  for k in ('typed_export','source_sha256','core_sha256','source_map_sha256','source_map_exact_spans','counts','native_binding'):
   l.require(old[k]==new[k],'original exact case observation differs '+k)
  l.require(new['source_map_exact_spans']==21,'original source map token count')
 def request(s,target='source-only'):return {'schema':l.REQUEST,'profile':l.PROFILE,'physical_adapter':l.ADAPTER,'target_scope':target,'source_sha256':l.pin(s)['sha256'],'contract':copy.deepcopy(l.CONTRACT)}
 first=(rr/'typed-1/source.hepta.experimental').read_bytes();second=(rr/'typed-2/source.hepta.experimental').read_bytes();lf_to_crlf=first.replace(b'\n',b'\r\n')
 custom=first.replace(b'fp_arithmetic',b'M'+b'x'*31).replace(b'add_binary64',b'F'+b'y'*31).replace(b'lhs',b'A'+b'a'*31).replace(b'rhs',b'B'+b'b'*31)
 positives=[('original_LF',first,'source-only'),('original_CRLF',second,'linux-x86_64-legacy-diagnostic'),('same_semantics_CRLF',lf_to_crlf,'source-only'),('no_final_delimiter',first.rstrip(b'\n'),'source-only'),('bounded_32_char_names',custom,'source-only')]
 results=[]
 for name,s,target in positives:
  x=request(s,target);v=l.review(typed,records,s,x);l.require(v['status']=='review_projection' and v['execution_authority']=='none' and v['compiled_or_executed_by_wrapper'] is False and v['independent_original_span_count']==21 and len(v['source_map_bindings'])==6,'legacy actual map review differs '+name)
  l.require(l.validate_projection(typed,records,s,x,l.wire(v))==v,'legacy exact projection validation differs');results.append({'case':name,'source_sha256':l.pin(s)['sha256'],'request':x,'actual_projection':v})
 one, two, same,no_eof,customr=[x['actual_projection'] for x in results]
 l.require(one['typed_core_identity']==same['typed_core_identity']==no_eof['typed_core_identity'] and len({one['original_source_map_identity']['sha256'],same['original_source_map_identity']['sha256'],no_eof['original_source_map_identity']['sha256']})==3 and one['typed_core_identity']!=two['typed_core_identity']!=customr['typed_core_identity'],'logical Core vs exact source map distinction differs')
 for i,v in enumerate((one,two),1):
  l.require(typed.wire(v['original_source_map'])==(rr/f'typed-{i}/source-map.json').read_bytes() and typed.wire(v['typed_core'])==(rr/f'typed-{i}/canonical-core.json').read_bytes(),'new review map differs from actual original replay artifact')
 neg=[]
 def reqmut(label,key,v,code):x=request(first);x[key]=v;neg.append((label,first,x,code))
 reqmut('wrong_schema','schema','hepta.hia.experimental.legacy-typed-map-review-request.v2','E_REQUEST_SCHEMA')
 reqmut('ordinary_typed_FP_profile','profile','hepta.hia.program.v9','E_PROFILE')
 reqmut('new_contextual_FP_profile','profile','hepta.hia.experimental.contextual-fp-selection.v1','E_PROFILE')
 reqmut('raw_hardware_packet_adapter','physical_adapter','fixed-mixed-hardware-packet-1549.v1','E_ADAPTER_SCOPE')
 reqmut('raw_scalar_packet_adapter','physical_adapter','binary64_hw_packets','E_ADAPTER_SCOPE')
 reqmut('A64_guest_not_legacy_x64','target_scope','linux-aarch64-qemu-guest-diagnostic','E_TARGET_SCOPE')
 reqmut('physical_Android','target_scope','physical-android-aarch64','E_TARGET_SCOPE')
 reqmut('wrong_source_digest','source_sha256','0'*64,'E_SOURCE_PIN')
 for label,key,v in [('canonical_nan_not_status','nonfinite_input','propagate-canonical-nan'),('single_raw_result','result_types',['u64']),('new_mixed_operation','operation','binary64_mixed_bits'),('wrong_rounding','rounding','rtz'),('raw_u64_triple','argument_types',['u64','u64','u64'])]:
  x=request(first);x['contract'][key]=v;neg.append((label,first,x,'E_CONTRACT'))
 for label,s in [('wrong_operation_mul',first.replace(b'f64.add.rne.finite.status',b'f64.mul.rne.finite.status')),('wrong_operation_mixed',first.replace(b'f64.add.rne.finite.status',b'f64.mixed.rne')),('wrong_type',first.replace(b'lhs:f64',b'lhs:f32')),('wrong_raw_transport',first.replace(b'lhs:f64',b'lhs:u64')),('wrong_return_order',first.replace(b'ret(status,result)',b'ret(result,status)')),('wrong_operand_order',first.replace(b'.status(lhs,rhs)',b'.status(rhs,lhs)')),('wrong_effect',first.replace(b'effects()',b'effects(read)')),('bare_CR',first.replace(b'\n',b'\r',1)),('extra_operation',first.replace(b'  ret(',b'  result:f64 = const 1\n  ret(')),('name_over_32',first.replace(b'fp_arithmetic',b'M'+b'x'*32)),('duplicate_argument',first.replace(b'rhs',b'lhs'))]:
  neg.append((label,s,request(s),'E_ORIGINAL_TYPED_REJECTION'))
 x=request(first);x['execute']=True;neg.append(('unrequested_execution_field',first,x,'E_REQUEST_SCHEMA'))
 empty=b'';neg.append(('empty_source',empty,request(empty),'E_SOURCE_BOUND'))
 negrows=[]
 for label,s,x,code in neg:
  v=l.review(typed,records,s,x);l.require(v['status']=='refused' and v['code']==code and v['execution_authority']=='none','legacy review negative failed '+label);negrows.append({'case':label,'source':l.pin(s),'request':x,'actual':v})
 tamper=[]
 for name,edit in [('forged_core',lambda x:x['typed_core_identity'].update({'sha256':'0'*64})),('forged_source_map',lambda x:x['original_source_map']['spans']['arg0'].update({'lexeme':'rhs'})),('swapped_binding',lambda x:x['source_map_bindings'][0].update({'use_token':'out1'})),('forged_physical_adapter',lambda x:x.update({'original_physical_adapter':'fixed-mixed-hardware-packet-1549.v1'})),('forged_authority',lambda x:x.update({'execution_authority':'production'})),('forged_standard_source_map',lambda x:x['original_source_map'].update({'standard_source_map':True}))]:
  y=copy.deepcopy(one);edit(y)
  try:l.validate_projection(typed,records,first,request(first),l.wire(y))
  except ValueError as e:tamper.append({'case':name,'actual_refusal':str(e)})
  else:raise ValueError('tampered review accepted '+name)
 try:l.validate_projection(typed,records,lf_to_crlf,request(lf_to_crlf),l.wire(one))
 except ValueError as e:tamper.append({'case':'same_semantic_core_but_stale_LF_source_map','actual_refusal':str(e)})
 else:raise ValueError('stale CRLF/LF mapping accepted')
 out.mkdir(mode=0o700);examples=[]
 for label,s,x,expected in [('LEGACY_LF',first,request(first),'review_projection'),('LEGACY_CRLF',second,request(second,'linux-x86_64-legacy-diagnostic'),'review_projection'),('REFUSED_NEW_RAW_PACKET',first,dict(request(first),physical_adapter='fixed-mixed-hardware-packet-1549.v1'),'refused')]:
  sp=out/(label+'.hepta.experimental');rp=out/(label+'.request.json');sp.write_bytes(s);rp.write_bytes(l.wire(x));proc=subprocess.run([sys.executable,'-I','-B',str(HERE/'legacy_typed_map.py'),'--hepta',str(root),'--z3-package',str(a.z3_package.resolve()),'--source',str(sp),'--request',str(rp)],capture_output=True,timeout=20)
  l.require(proc.returncode==0 and not proc.stderr,'actual legacy read-only CLI failure');v=json.loads(proc.stdout);l.require(v==l.review(typed,records,s,x) and v['status']==expected,'actual CLI projection differs');examples.append({'source_file':sp.name,'request_file':rp.name,'source':l.pin(s),'request':l.pin(rp.read_bytes()),'actual_CLI_stdout':v})
 # Preserve actual original source/core/map/receipt/queries only.
 # Machine binaries stay local, with exact receipt/object SHA in report.
 members={}
 for i in (1,2):
  for name in ('source.hepta.experimental','canonical-core.json','source-map.json','adapter-receipt.json','proof-queries.json'):
   members[f'typed-{i}/{name}']=(rr/f'typed-{i}'/name).read_bytes()
 archive=out/'ORIGINAL_REPLAY_MAP_RECEIPTS.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,b in sorted(members.items()):
   zi=zipfile.ZipInfo(name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(archive) as z:l.require({n:z.read(n) for n in z.namelist()}==members,'exact map/receipt archive differs')
 l.require(not l.git(root,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.legacy-typed-map-review-1549.v1','status':'ACTUAL_UNCHANGED_ORIGINAL_TYPED_ADAPTER_REPLAY_AND_READ_ONLY_MAP_PROJECTION_PASS','original_commit':l.ORIG,'original_tree':l.ORIG_TREE,'exact_stock_core':l.CORE,'exact_stock_tree':l.TREE,'exact_original_source_preimages':records,'actual_original_historical_report':l.pin(original_raw),'actual_unmodified_original_replay_report':l.pin(replay_raw),'actual_original_native_observation_raw':l.pin(observations),'raw_native_observation_exact_historical_match':True,'actual_original_native_calls':replay['native_calls'],'actual_original_mode_canaries':replay['mode_canaries'],'actual_original_22_controls_exact_historical_match':True,'actual_legacy_map_positive_reviews':results,'actual_legacy_map_negative_controls':negrows,'actual_tampered_projection_refusals':tamper,'actual_readonly_CLI_examples':examples,'actual_original_map_receipt_archive':l.pin(archive.read_bytes()),'artifact_members':{k:l.pin(v) for k,v in members.items()},'wrapper_compiled_or_executed_machine':False,'old_original_qualifier_local_native_execution':True,'ordinary_typed_FP_admission_changed':False,'installed_MCP_tool_changed':False,'production_or_owner_authority':False}
 b=l.wire(report);l.require(not any(x in b for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in report');(out/'ACTUAL_MAP_REVIEW.json').write_bytes(b);print(json.dumps({'report':l.pin(b),'original_calls':replay['native_calls'],'raw_historical_match':True,'positive':len(results),'negative':len(negrows),'tampered':len(tamper),'CLI':len(examples)},sort_keys=True))
if __name__=='__main__':main()
