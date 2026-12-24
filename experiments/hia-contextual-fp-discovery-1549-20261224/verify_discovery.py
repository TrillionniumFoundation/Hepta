#!/usr/bin/env python3
"""Actual read-only source discovery contract matrix and refusal controls."""
import argparse,copy,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import contextual_selection as c
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 root=a.hepta.resolve(strict=True);raw=a.manifest.read_bytes();m=c.validate_manifest(root,raw);out=a.output.absolute();c.require(not out.exists() and not out.is_relative_to(root),'fresh external output only')
 def req(op=c.OP,target='linux-x86_64-native-diagnostic',objective='qualified-correctness-review',allow=False):
  return {'schema':c.REQUEST_SCHEMA,'manifest_sha256':c.MANIFEST_SHA,'profile':c.PROFILE,'operation':op,'shape':c.SHAPES[op][0],'raw_argument_count':c.SHAPES[op][1],'raw_result_count':1,'semantics':copy.deepcopy(c.SEMANTICS),'target_scope':target,'objective':objective,'allow_fixed_hardware_candidate':allow}
 def result_code(v):return v['candidate_id'] if v['status']=='review_recommendation' else v['code']
 # Independent explicit expected table for bounded discovery context:
 # all6 operations ×4 targets ×3 purposes ×2 opt-in values.
 matrix=[];counts={}
 for op in c.SHAPES:
  for target in c.TARGETS:
   for objective in c.OBJECTIVES:
    for allow in (False,True):
     x=req(op,target,objective,allow);actual=c.discover(raw,x)
     if objective=='portable-source':
      expected='E_NO_EXACT_PURE_SCOPE' if target.endswith('qemu-guest-diagnostic') else c.PURE_ID
     elif objective=='qualified-correctness-review':
      if target.endswith('qemu-guest-diagnostic'):expected=c.HW_ID if (op==c.OP and allow) else 'E_NO_EXACT_EVIDENCE'
      else:expected=c.PURE_ID
     elif target=='linux-x86_64-native-diagnostic' and op==c.OP:expected=c.HW_ID if allow else 'E_OPT_IN'
     else:expected='E_UNMEASURED_PERFORMANCE'
     c.require(result_code(actual)==expected,'actual discovery matrix differs '+str((op,target,objective,allow,actual)))
     c.require(actual['execution_authority']=='none' and actual['installed_MCP_tool'] is False and actual['production_selection'] is False,'actual discovery unexpectedly grants authority')
     if actual['status']=='review_recommendation':
      cap=m['candidates'][actual['candidate_id']];c.require(actual['source']==cap['source'] and actual['core']==cap['core'] and actual['target_evidence']==cap['target_evidence'][target] and actual['ordinary_typed_FP'] is False,'actual recommendation scope drift')
      c.require(('actual_measured_comparison' in actual)==(objective=='measured-mixed-performance-review'),'unrequested or missing actual performance projection')
     codes=result_code(actual);counts[codes]=counts.get(codes,0)+1
     matrix.append({'request':x,'expected':expected,'actual':codes,'actual_result_sha256':c.pin(c.wire(actual))['sha256']})
 c.require(len(matrix)==144,'exact context matrix size')
 # Deliberate malformed and semantic mismatch cases, all actual refusal.
 base=req(c.OP,'linux-x86_64-native-diagnostic','measured-mixed-performance-review',True)
 negatives=[]
 def change(name,key,value,code):
  x=copy.deepcopy(base);x[key]=value;negatives.append((name,x,code))
 def sem(name,key,value):
  x=copy.deepcopy(base);x['semantics'][key]=value;negatives.append((name,x,'E_SEMANTICS'))
 change('wrong_request_version','schema','hepta.hia.experimental.contextual-fp-selection-request.v2','E_REQUEST_SCHEMA')
 change('forged_manifest_sha','manifest_sha256','0'*64,'E_MANIFEST_PIN')
 change('ordinary_production_profile','profile','hepta.hia.production.fp','E_PROFILE')
 change('unknown_operation','operation','f64.expm1','E_OPERATION')
 change('nonstring_operation','operation',['binary64_mixed_bits'],'E_OPERATION')
 change('reordered_rounding_shape','shape','sqrt(abs((a*b+c-a)/b))+0','E_SHAPE')
 change('fused_shape','shape','sqrt(abs((fma(a,b,c)-a)/b))','E_SHAPE')
 change('wrong_raw_argument_count','raw_argument_count',2,'E_ABI')
 change('bool_raw_argument_count','raw_argument_count',True,'E_ABI')
 change('aggregate_status_result','raw_result_count',2,'E_ABI')
 change('bool_raw_result_count','raw_result_count',True,'E_ABI')
 sem('typed_f64_ABI','number_encoding','typed-f64')
 sem('directed_rounding','rounding','RTZ')
 sem('NaN_payload_propagation','nan','preserve-payload')
 sem('exception_flags_exposure','exception_flags','exposed')
 sem('FTZ_required','subnormal','flush-to-zero')
 sem('signed_zero_collapse','signed_zero','normalize-positive-zero')
 sem('FMA_allowed','fma',True)
 sem('number_not_bool_FMA','fma',0)
 sem('caller_FP_environment_clobber','caller_fp_environment','not-preserved')
 change('physical_Android','target_scope','physical-android-aarch64','E_TARGET_SCOPE')
 change('physical_macOS','target_scope','macos-arm64','E_TARGET_SCOPE')
 change('Windows','target_scope','windows-x86_64','E_TARGET_SCOPE')
 change('ambiguous_generic_ARM','target_scope','aarch64','E_TARGET_SCOPE')
 change('unreviewed_objective','objective','execute-now','E_OBJECTIVE')
 change('hardware_opt_in_missing','allow_fixed_hardware_candidate',False,'E_OPT_IN')
 change('hardware_opt_in_string','allow_fixed_hardware_candidate','true','E_OPT_IN')
 change('guest_without_performance_evidence','target_scope','linux-aarch64-qemu-guest-diagnostic','E_UNMEASURED_PERFORMANCE')
 x=copy.deepcopy(base);x['execute']=True;negatives.append(('unrequested_execute_field',x,'E_REQUEST_SCHEMA'))
 x=copy.deepcopy(base);x.pop('profile');negatives.append(('omitted_profile_field',x,'E_REQUEST_SCHEMA'))
 x=copy.deepcopy(base);x['semantics']['arbitrary_flag']=True;negatives.append(('extra_semantic_field',x,'E_SEMANTICS'))
 x=req('binary64_add_bits','linux-x86_64-native-diagnostic','measured-mixed-performance-review',True);negatives.append(('untimed_scalar_performance',x,'E_UNMEASURED_PERFORMANCE'))
 x=req('binary64_add_bits','linux-aarch64-qemu-guest-diagnostic','qualified-correctness-review',True);negatives.append(('individual_scalar_not_in_exact_coalesced_guest_scope',x,'E_NO_EXACT_EVIDENCE'))
 x=req(c.OP,'linux-aarch64-qemu-guest-diagnostic','portable-source',True);negatives.append(('coalesced_pure_guest_not_qualified',x,'E_NO_EXACT_PURE_SCOPE'))
 x=req(c.OP,'linux-aarch64-qemu-guest-diagnostic','qualified-correctness-review',False);negatives.append(('no_hardware_opt_in_for_guest',x,'E_NO_EXACT_EVIDENCE'))
 neg_rows=[]
 for name,x,code in negatives:
  actual=c.discover(raw,x);c.require(actual['status']=='refused' and actual['code']==code and actual['execution_authority']=='none','negative control failed '+name);neg_rows.append({'case':name,'request':x,'expected':code,'actual':actual})
 # Tamper manifests and recompute request digest: still refused via exact
 # canonical reviewed pin, both direct discovery and full root validation.
 altered=[]
 mutations=[
  ('forged_physical_ARM_scope',lambda x:x['candidates'][c.HW_ID]['target_evidence'].update({'physical-arm64':{'status':'fake'}})),
  ('forged_installed_MCP',lambda x:x.update({'installed_MCP_tool':True})),
  ('forged_ordinary_typed_admission',lambda x:x['ordinary_typed_FP_admission']['f64'].update({'accepted':True})),
  ('forged_source_sha',lambda x:x['candidates'][c.PURE_ID]['source']['stored'].update({'sha256':'0'*64})),
  ('forged_measured_speed',lambda x:x['candidates'][c.HW_ID]['measured_performance']['corpora']['normal']['median_paired_packet_over_arm_ratio'].update({'Rust':0.00001})),
  ('forged_a64_pure_guest_execution',lambda x:x['candidates'][c.PURE_ID]['target_evidence'].update({'linux-aarch64-qemu-guest-diagnostic':{'status':'fake'}})),
  ('forged_production_selection',lambda x:x.update({'production_selection':True}))]
 for label,edit in mutations:
  x=copy.deepcopy(m);edit(x);b=c.wire(x);request=copy.deepcopy(base);request['manifest_sha256']=c.pin(b)['sha256'];direct=c.discover(b,request);c.require(direct['code']=='E_MANIFEST_PIN','forged direct manifest admitted')
  try:c.validate_manifest(root,b)
  except ValueError as e:altered.append({'case':label,'recomputed_tampered_pin':c.pin(b),'actual_direct_refusal':direct,'actual_immutable_validation_refusal':str(e)})
  else:raise ValueError('forged manifest accepted '+label)
 parse_rows=[]
 for label,b in [('duplicate_schema',b'{"schema":"x","schema":"y"}'),('duplicate_nested_key',b'{"semantics":{"fma":true,"fma":false}}'),('malformed_JSON',b'{'),('nonfinite_JSON_constant',b'{"x":NaN}'),('oversized_request',b' '*16385),('empty_request',b'')]:
  try:c.parse_request(b)
  except ValueError as e:parse_rows.append({'case':label,'actual_refusal':str(e),'input':c.pin(b)})
  else:raise ValueError('invalid raw JSON accepted '+label)
 # Actual command line read-only generator/check+select for four representative
 # review or refusal requests. No machine emit/execute or external tool call.
 samples=[
  ('REQUEST_X64_MIXED_PERFORMANCE.json',base,c.HW_ID),
  ('REQUEST_A64_GUEST_CORRECTNESS.json',req(c.OP,'linux-aarch64-qemu-guest-diagnostic','qualified-correctness-review',True),c.HW_ID),
  ('REQUEST_PURE_PORTABLE.json',req('binary64_div_bits','source-only','portable-source',False),c.PURE_ID),
  ('REQUEST_PHYSICAL_ARM_REFUSAL.json',dict(base,target_scope='physical-android-aarch64'),'E_TARGET_SCOPE')]
 out.mkdir(mode=0o700);examples=[]
 for name,x,expect in samples:
  path=out/name;path.write_bytes(c.wire(x))
  proc=subprocess.run([sys.executable,'-I','-B',str(HERE/'contextual_selection.py'),'--hepta',str(root),'--manifest',str(a.manifest.resolve()),'--request',str(path)],capture_output=True,timeout=20);c.require(proc.returncode==0 and not proc.stderr,'actual CLI failed '+proc.stderr.decode()[-200:]);actual=json.loads(proc.stdout)
  c.require(actual==c.discover(raw,x) and result_code(actual)==expect,'actual CLI exact result differs');examples.append({'request_file':name,'request':c.pin(path.read_bytes()),'actual_CLI_stdout':actual})
 c.require(not c.git(root,'status','--short'),'stock source changed during read-only discovery')
 report={'schema':'hepta.audit.contextual-fp-source-discovery-1549.v1','status':'ACTUAL_IMMUTABLE_SOURCE_DISCOVERY_MATRIX_AND_REFUSAL_CONTROLS_PASS','manifest':c.pin(raw),'exact_stock_core':c.CORE,'exact_stock_tree':c.TREE,'actual_read_only_source_revalidation':True,'actual_context_matrix_count':len(matrix),'actual_context_matrix_status_counts':counts,'actual_context_matrix':matrix,'actual_semantic_and_scope_negative_controls':neg_rows,'actual_tampered_manifest_controls':altered,'actual_invalid_raw_JSON_controls':parse_rows,'actual_CLI_examples':examples,'ordinary_typed_FP_admission':m['ordinary_typed_FP_admission'],'machine_emit_or_execute_performed':False,'ordinary_registry_or_installed_MCP_changed':False,'source_review_only':True}
 b=c.wire(report);c.require(not any(x in b for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in public report');(out/'ACTUAL_DISCOVERY_TESTS.json').write_bytes(b);print(json.dumps({'actual_report':c.pin(b),'matrix':len(matrix),'counts':counts,'negative':len(neg_rows),'tampered':len(altered),'invalid_JSON':len(parse_rows),'CLI':len(examples)},sort_keys=True))
if __name__=='__main__':main()
