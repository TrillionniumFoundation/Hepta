from pathlib import Path
import hashlib,json,ast
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
root=Path('/tmp/hia-wave9-convergence/source'); p=Path('/tmp/hia24d-current/1953-builder-functional');obs=p/'observations';b=obs/'cold-build';cold=Path('/tmp/hia24d-current/1953-cold.json')
c=json.loads(cold.read_bytes()); o=json.loads((obs/'observations.json').read_bytes()); r=json.loads((b/'build.json').read_bytes()); owner=json.loads((p/'owner.json').read_bytes()); stderr=(p/'stderr.log').read_text()
assert owner['returncode']==0 and owner['exit_observed_before_deadline'] and owner['cleanup']['observed_echild'] and not owner['cleanup']['remaining_direct_children'] and owner['qualification_seconds']==180 and owner['cleanup_seconds']==3
methods=next(x for x in ast.parse((root/'tests/test_hia_source_build.py').read_text()).body if isinstance(x,ast.ClassDef) and x.name=='SourceBuilderNativeTests')
allmethods={x.name for x in methods.body if isinstance(x,ast.FunctionDef) and x.name.startswith('test_')}
selected=ast.literal_eval(next(v.value for v in ast.parse(Path('/tmp/hia-wave9-convergence/provenance/1953-builder-functional.py').read_text()).body if isinstance(v,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='selected' for x in v.targets)))
assert len(allmethods)==16 and len(set(selected))==14
excluded=sorted(allmethods-set(selected));assert excluded==['test_copied_executable_empty_PATH_and_no_external_runtime','test_real_EPIPE_after_a_written_prefix_exits_with_io_status']
assert all(any(line.startswith(name+' (') and line.endswith(' ... ok') for line in stderr.splitlines()) for name in selected)
assert 'Ran 14 tests in 53.224s' in stderr and stderr.rstrip().endswith('OK')
assert c['source_manifest']==r['source_manifest'] and len(c['source_manifest'])==5365
for name,h in c['source_manifest'].items():assert sha(root/name)==h
assert sha(cold)==r['cold_report_sha256'] and sha(b/'captured-compiler.image.bin')==r['compiler_sha256']==o['compiler_sha256']
assert sha(b/'hia-source-build')==r['executable_sha256']==o['executable_sha256'] and sha(b/'sourcekit.bin')==r['sourcekit_sha256']
assert sha(obs/'case-14/hia-source-build')==r['executable_sha256'] and sha(obs/'case-14/sourcekit.bin')==r['sourcekit_sha256']
for name,h in o['sources'].items():assert sha(root/name)==h
components={}
for role in ('policy','packer'):
 q=json.loads((b/(role+'.receipt.json')).read_bytes()); assert sha(b/(role+'.image.bin'))==r['image_sha256'][role]==q['produced_sha256'] and sha(b/(role+'.input.bin'))==q['input_sha256'] and sha(b/(role+'.output.bin'))==q['output_sha256'] and q['abi_status']==0 and q['source_unchanged'];components[role]=q['produced_sha256']
assert len(o['observations'])==58 and not r['whole_native_delivery_qualified']
previous=json.load(open('hia-1702-evidence/1758-observed-builder.json')); assert previous['executable_sha256']==r['executable_sha256'] and previous['sourcekit_sha256']==r['sourcekit_sha256'] and previous['component_sha256']==components
out={'schema':'hepta.hia.dot.1953.source-builder-scoped-functional-observation.v1','source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','source_tree':'bd3651b5ed81e4dbb8675caaa558d065f80ae31a','source_count':5365,'status':'SEPARATE_SCOPED_14_FUNCTIONAL_TESTS_PASS_NOT_FULL_BUILDER_GATE','actual_functional_selected_tests':selected,'test_class_methods':16,'actual_functional_test_time_seconds':53.224,'actual_functional_observations':58,'other_test_class_methods_not_run':excluded,'current_matching_cold_sha256':sha(cold),'owner_echild':True,'owner_receipt_sha256':sha(p/'owner.json'),'terminal_stderr_sha256':sha(p/'stderr.log'),'observations_sha256':sha(obs/'observations.json'),'source_builder_manifest_sha256':sha(b/'build.json'),'compiler_sha256':r['compiler_sha256'],'executable_sha256':r['executable_sha256'],'sourcekit_sha256':r['sourcekit_sha256'],'component_sha256':components,'identical_artifacts_to_prior_1758':True,'prior_independent_benign_strace_returncode':previous['independent_benign_strace_returncode'],'prior_independent_benign_strace_stderr_sha256':previous['independent_benign_strace_stderr_sha256'],'prior_independent_benign_trace_bytes':previous['independent_benign_trace_bytes'],'prior_trace_refusal':previous['trace_refusal'],'original_trace_requirement_not_waived':True,'original_full_builder_gate_qualified':False,'installed_qualified':False,'whole_cli_qualified':False,'whole_native_delivery_qualified':False,'production_activated':False}
Path('/tmp/hia-wave9-convergence/provenance/1953-observed-builder.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print('PASS',len(o['observations']))
