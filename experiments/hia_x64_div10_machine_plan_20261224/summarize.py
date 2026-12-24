from pathlib import Path
from hashlib import sha256
import ast,importlib.util,subprocess,json,statistics,platform,sys
D=Path(__file__).resolve().parent;R=D.parent
def h(p):return sha256(p.read_bytes()).hexdigest()
# Independently show the scalar source is exactly the already proved #604
# algorithm body, not a new disguised program or a compiler substitution.
a=ast.parse((D/'generate.py').read_text());text=next(ast.literal_eval(n.value) for n in a.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='SOURCE')
new=ast.parse(text).body[0]
p=R/'runtime-usage-div10-opt-591-lab/generate.py';spec=importlib.util.spec_from_file_location('old_usage_generator',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old=next(x for x in ast.parse(m.source()).body if x.name=='div10')
assert ast.dump(ast.Module(body=new.body,type_ignores=[]))==ast.dump(ast.Module(body=old.body,type_ignores=[]))
oldproof=json.loads((p.parent/'proof-summary.json').read_text());assert oldproof['obligations']['final_exact_division']['status']=='unsat'
assert oldproof['source_sha256']=='c7c575bcbc6c190f58f18452908045ebd99b2237797d8db68c494fe411d95d27'
ourproof=json.loads((D/'plan-proof-summary.json').read_text())
plan=(D/'explicit-plan.bin').read_bytes()
assert (D/'cpp_div10.text.bin').read_bytes()==plan
r={}
for f in ('raw-benchmark.json','isolated-text-benchmark.json'):
 raw=json.loads((D/f).read_text());assert raw['validated_values_per_arm']==262144 and len(raw['trials'])==36
 assert len({x['checksum'] for x in raw['trials']})==1
 res={}
 for arm in ('hia_ordinary_direct','hia_explicit_machine_plan','cpp_O3','rust_O3'):
  rows=[x for x in raw['trials'] if x['arm']==arm];assert len(rows)==9
  res[arm]={'median_process_cpu_ns_per_call':statistics.median(x['process_cpu_ns']/raw['calls_per_trial'] for x in rows),'median_wall_ns_per_call':statistics.median(x['wall_ns']/raw['calls_per_trial'] for x in rows)}
 r[f]={'raw_sha256':h(D/f),'validated_values_per_arm':raw['validated_values_per_arm'],'calls_per_trial':raw['calls_per_trial'],'trial_rows':len(raw['trials']),'results':res}
summary={'scope':'one exact SysV integer div10 leaf; ordinary HIA Direct vs explicitly authored verified machine plan vs actual optimized Rust/C++; not general performance','core_commit':'9a82b6d732ea3458b25f44ca1c5e7a611d092e07','source_sha256':h(D/'div10.hepta'),'exact_algorithm_ast_equivalent_to_prior_604':True,'prior_source_sha256':oldproof['source_sha256'],'prior_proof_sha256':h(p.parent/'proof-summary.json'),'supplied_machine_proof_sha256':h(D/'plan-proof-summary.json'),'explicit_code_hex':plan.hex(),'explicit_machine_sha256':h(D/'explicit-plan.bin'),'cpp_machine_code_identical':True,'cpp_text_bytes':len((D/'cpp_div10.text.bin').read_bytes()),'rust_text_bytes':len((D/'rust_div10.text.bin').read_bytes()),'rust_text_hex':(D/'rust_div10.text.bin').read_bytes().hex(),'ordinary_hia_core_function_and_wrapper_text_bytes':{'function':0x318,'wrapper':0x39},'tool_versions':{'gcc':subprocess.check_output(['g++','--version'],text=True).splitlines()[0],'rust':subprocess.check_output([str(R/'hia-rust-toolchain-isolated/rustup/toolchains/1.95.0-x86_64-unknown-linux-gnu/bin/rustc'),'--version'],text=True).strip()},'host':{'machine':platform.machine(),'os':platform.system()},'concurrent_other_jobs':True,'results':r,'production':False}
(D/'summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
print('source exact AST and machine code parity',summary['cpp_machine_code_identical'],len(plan))
