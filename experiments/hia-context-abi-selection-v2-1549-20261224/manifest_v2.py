"""Versioned exact additive evidence lookup. V1 rows are preserved byte-for-byte."""
import gzip,hashlib,importlib.util,json
from pathlib import Path
V1_COMMIT='5c9e2e23040739022c221b8419d2fc03a1b7b335';V1_TREE='0027176e8e161a53eea5e060683bd96d180feaa2';V1_MANIFEST='231eb1cfa303e4c2ba6065932bf3eb2c13088a29f943763f0e946cf7b509e800'
V1_FILES={'manifest.py':'478fda09d674dca6d02efa318d0c538b115a5db6b306ea728b1972e9da499b5d','manifest.json.gz':'aae9bc790544ef637f2998b66bf575fd58c246085715a8d26ae7619aec3d82a6','selector.hepta':'7e3fb629697182cc3e4ef4dd8ed40405ef46637ecd95183a62434e14ada22b45','query.py':'41043ab7ee2a76b37c072258a975bb0e8bcf22da3fac43517331398cdf48ab59','qualify.py':'4db45b38f2468ebcd2c47525f78d7105913d009436549d60eed806acbb336168','actual/PUBLIC_REPORT.json.gz':'94b7bf7fcb6768be9b7fc23ee188cb3d2603ba36fcae7adc136094e324d5bc85'}
P_COMMIT='d213f7ca801962845e6735ceba188f6f6524490a';P_TREE='5bf0c448844fb6fc345f72623abc212a5f200cf6';P_RAW_SHA='9293e7e1fee3712b84033a27f01a9df3da6fc2221c2c0edbbcfbda5e25f95190';P_GZIP_SHA='423798bd73dd84adf51e107925caad726f4113a4d3f46e787ead6d0936a1fb0e';P_CONTROLS_SHA='752dfd2a4ee3f35b04f389e866459560ce381db83afe416c3cad2ee2056f68ed';P_PATH='experiments/hia-typed-stack-pressure-1549-20261224/actual/'
NS=1<<63
# Exact physical profiles, logical source order and selected physical positions.
PRESSURE={
 'fp32_ninth_stack':{'prototype':1,'operation':'fma','argument_shapes':['f32']*9,'result_shape':'f32','logical_arity':3,'selected_physical_indices':[0,7,8]},
 'fp64_ninth_stack':{'prototype':2,'operation':'fma','argument_shapes':['f64']*9,'result_shape':'f64','logical_arity':3,'selected_physical_indices':[0,7,8]},
 'mixed_ninth_integer_stack':{'prototype':3,'operation':'mixed_0','argument_shapes':['u64']*9+['f32','f64'],'result_shape':'f32','logical_arity':3,'selected_physical_indices':[9,10,8]}}
MANIFEST_SHA='2c8cd95a8407ed0f9e6c7fe48210bc13c9e70f79f4367883633ef0bd91bebe3a'
def req(x,m):
 if not x:raise ValueError(m)
def canonical(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canonical(x))
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def limbs(h):
 req(type(h)==str and len(h)==64 and all(c in '0123456789abcdef' for c in h),'exact full lowercase SHA256');return [int(h[i:i+16],16) for i in (0,16,32,48)]
def load_v1(path):
 path=Path(path).resolve()
 for name,h in V1_FILES.items():req(sha((path/name).read_bytes())==h,'exact immutable v1 file '+name)
 spec=importlib.util.spec_from_file_location('v1_manifest_exact',path/'manifest.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 x=m.load_manifest(path/'manifest.json.gz');req(m.MANIFEST_SHA==V1_MANIFEST and len(x['rows'])==110 and m.source(x)==(path/'selector.hepta').read_bytes(),'exact original v1 manifest and source')
 return m,x
def pressure_key(v1,target,profile):
 req(target in v1['targets'] and profile in PRESSURE,'exact stack pressure target/prototype')
 p=PRESSURE[profile];a=p['selected_physical_indices'];r=v1['shapes'][p['result_shape']]
 return NS|v1['targets'][target]|p['prototype']<<2|len(p['argument_shapes'])<<4|p['logical_arity']<<8|r<<10|a[0]<<15|a[1]<<19|a[2]<<23
def build(v1module,v1,report_path,controls_path):
 packed=Path(report_path).read_bytes();raw=gzip.decompress(packed);c=Path(controls_path).read_bytes();req(sha(raw)==P_RAW_SHA and sha(packed)==P_GZIP_SHA and sha(c)==P_CONTROLS_SHA,'exact #1823 terminal pressure report and independent controls');x=json.loads(raw);controls=json.loads(c)
 req(x['core']==v1['core'] and x['tree']==v1['tree'] and x['unified_commit']==v1['unified'] and x['unified_tree']==v1['unified_tree'] and x['status']=='ACTUAL_DETACHED_TYPED_STACK_PRESSURE_FP_ABI_ADAPTER_PASS' and not x['a64_guest_refusal'] and set(x['reports'])==set(PRESSURE),'exact stock/target pressure scope')
 req(controls['terminal_report_sha256']==P_RAW_SHA and controls['total_paired_rows']==768 and controls['total_changed_filler_words']==5120 and controls['status']=='ACTUAL_FIXTURE_PAIRED_FILLER_CONTROL_INDEPENDENT_PASS','exact pressure controls')
 req(set(x['ordinary_type_refusals'])=={'f32','f64','vec2f32','vec2f64','vec4f32'} and all('E_HIA_TYPE' in s for s in x['ordinary_type_refusals'].values()) and x['original_logical_parameter_budget_refusals']=={k:'raw_parameter_budget' for k in PRESSURE},'old refusals and physical/semantic boundary preserved')
 ref={'pr':1823,'commit':P_COMMIT,'tree':P_TREE,'path':P_PATH+'PUBLIC_REPORT.json.gz','raw_sha256':P_RAW_SHA,'gzip_sha256':P_GZIP_SHA,'git_blob':blob(packed),'pressure_controls_path':P_PATH+'PRESSURE_CONTROLS.json','pressure_controls_sha256':P_CONTROLS_SHA,'pressure_controls_git_blob':blob(c),'ordinary_refusals_sha256':digest(x['ordinary_type_refusals']),'logical_budget_refusals_sha256':digest(x['original_logical_parameter_budget_refusals'])}
 rows=list(v1['rows'])
 for name,p in PRESSURE.items():
  r=x['reports'][name];rawp=r['raw_projection'];cp=controls['profiles'][name];old=r['physical_pressure'];req(old['physical_arity']==len(p['argument_shapes']) and old['logical_arity']==3 and old['selected_indices']==p['selected_physical_indices'] and old['canonical_source_matches_prior'] and rawp['input_raw_words']==3 and rawp['output_raw_words']==1 and rawp['exports']==['entry0'] and rawp['exact_inverse_source_and_Core'] and rawp['ordinary_typed_admission'] is False,'exact physical vs logical source projection')
  req(cp['selected_indices']==p['selected_physical_indices'] and cp['both_targets_actual_qualified'] and cp['paired_equal_semantic_inputs_and_outputs']==256 and cp['fixture']==r['fixture'],'exact paired input control')
  for short,target in zip(('x64','a64'),('x64_sysv_native','a64_aapcs_qemu_guest')):
   t=r['targets'][short];req(t['checked_guest_exit']==0 and t['actual_typed_C_calls']>0 and t['actual_ABI_probe_calls']>0 and t['physical_A64'] is False and t['original_caps']==v1module.CAPS and len(t['modes'])==8 and 'PASS rows' in t['receipt'],'exact actual #1823 target')
   req(t['raw_binding']['no_rwx'] and t['adapter_binding']['no_rwx'] and t['raw_binding']['nonexec_stack'] and t['adapter_binding']['nonexec_stack'] and len(t['adapter_binding']['relocations'])==1 and all(z['executed'] is False for z in t['binding_mutations']),'actual exact linked bytes and refusal')
   row={'id':len(rows)+1,'key':pressure_key(v1,target,name),'target':target,'family':'stack_pressure','operation':p['operation'],'argument_shapes':p['argument_shapes'],'result_shape':p['result_shape'],'fixture':name,'physical_prototype':p['prototype'],'physical_arity':len(p['argument_shapes']),'logical_arity':3,'selected_physical_indices':p['selected_physical_indices'],'other_physical_slots':'explicit independent pressure only, not logical inputs','source_sha256':sha(r['unified_typed_source'].encode()),'raw_source_sha256':rawp['generated_source_sha256'],'raw_core_sha256':rawp['generated_core_sha256'],'raw_projection_sha256':digest(rawp),'raw_input_words':3,'raw_output_words':1,'raw_exports':rawp['exports'],'raw_object':t['raw_binding']['object'],'adapter_object':t['adapter_binding']['object'],'adapter_packet':t['adapter_packet'],'adapter_linked_text':t['adapter_binding']['linked_text'],'linked_executable':t['linked_executable'],'target_receipt_sha256':sha(t['receipt'].encode()),'target_evidence_sha256':digest(t),'reference_fixture':r['fixture'],'reference_rows':r['reference_rows'],'actual_C_calls':t['actual_typed_C_calls'],'actual_ABI_probes':t['actual_ABI_probe_calls'],'paired_filler_control':cp,'prior_report':ref,'ordinary_admission':False,'installed':False,'physical_A64':False}
   prior_family='mixed_scalar' if name=='mixed_ninth_integer_stack' else 'scalar'
   prior_fixture='mixed_0' if name=='mixed_ninth_integer_stack' else 'f32_fma' if name=='fp32_ninth_stack' else 'f64_fma'
   matches=[v for v in v1['rows'] if (v['family'],v['fixture'],v['target'])==(prior_family,prior_fixture,target)]
   req(len(matches)==1 and all(matches[0][k]==row[k] for k in ('source_sha256','raw_source_sha256','raw_core_sha256','raw_projection_sha256','raw_input_words','raw_output_words','raw_exports','raw_object')),'pressure exact prior raw source/Core/object identity')
   row['contract_sha256']=digest(row);rows.append(row)
 req(canonical(rows[:110])==canonical(v1['rows']) and len(rows)==116 and len({r['key'] for r in rows})==116 and len({r['contract_sha256'] for r in rows})==116,'exact additive row IDs/key/hash identity')
 req(all(r['key']<NS for r in rows[:110]) and all(r['key']&NS for r in rows[110:]),'disjoint extension namespace')
 return {'schema':'hia.contextual.physical-abi-evidence-selector.v2','v1_commit':V1_COMMIT,'v1_tree':V1_TREE,'v1_manifest_sha256':V1_MANIFEST,'v1_rows_sha256':digest(v1['rows']),'core':v1['core'],'tree':v1['tree'],'unified':v1['unified'],'unified_tree':v1['unified_tree'],'v1_reports':v1['reports'],'v1_families':v1['families'],'v1_targets':v1['targets'],'v1_shapes':v1['shapes'],'v1_operations':v1['operations'],'v1_key_fields':v1['key_fields'],'pressure_report':ref,'pressure_profiles':PRESSURE,'pressure_key_fields':{'target':[0,2],'prototype':[2,2],'physical_arity':[4,4],'logical_arity':[8,2],'result':[10,5],'semantic_index0':[15,4],'semantic_index1':[19,4],'semantic_index2':[23,4],'reserved':[27,36],'extension_marker':[63,1]},'rows':rows,'scope':'exact detached prior observed physical ABI evidence selection only','refusals':v1['refusals']+['unlisted physical pressure prototype','logical vs physical arity mismatch','selected physical mapping mismatch','ordinary expanded argument budget','any v1 reserved bit without exact explicit v2 key and contract']}
def load_manifest(path):
 raw=gzip.decompress(Path(path).read_bytes());req(sha(raw)==MANIFEST_SHA,'exact immutable v2 manifest digest');m=json.loads(raw);req(len(m['rows'])==116 and m['schema'].endswith('.v2') and m['v1_manifest_sha256']==V1_MANIFEST and digest(m['rows'][:110])==m['v1_rows_sha256'],'exact v1 row prefix')
 keys=set()
 for i,r in enumerate(m['rows'],1):
  d=dict(r);h=d.pop('contract_sha256');req(r['id']==i and digest(d)==h and r['key'] not in keys and not r['ordinary_admission'] and not r['installed'] and not r['physical_A64'],'exact row contract');keys.add(r['key'])
  if i>110:
   req(r['family']=='stack_pressure' and r['key']==pressure_key({'targets':m['v1_targets'],'shapes':m['v1_shapes']},r['target'],r['fixture']) and r['logical_arity']==3 and len(r['argument_shapes'])==r['physical_arity'] and r['selected_physical_indices']==PRESSURE[r['fixture']]['selected_physical_indices'],'exact stack-pressure shape')
 return m
def source(v1module,m):
 return v1module.source(m).replace(b'contextual_abi_evidence_selector\n',b'contextual_abi_evidence_selector_v2\n',1)
