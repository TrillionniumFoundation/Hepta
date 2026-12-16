"""Bind the completed CFG owner mechanics to the actual two-module loop inputs."""
from pathlib import Path
import ast,difflib,hashlib,json
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'current-budgeted-cfg-build-002'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def replace(s,a,b,count=1):
 assert s.count(a)==count,(a,s.count(a),count)
 return s.replace(a,b)
def assignment(s,name,value):
 n=next(n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
 return replace(s,ast.get_source_segment(s,n),name+' = '+repr(value))
def funcs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
expected=pin((HERE/'INPUTS.json').read_bytes())
phases=('prepare','frontend0','frontend1','object0','object1','link','inspect')
phase_old=(OLD/'component_phase.py').read_text()
assert pin(phase_old.encode())['git_blob']=='1995962aee9d18687a7877b06b114461880ec0ac'
phase=assignment(assignment(phase_old,'INPUTS_PIN',expected),'PHASES',phases)
phase=phase.replace('current-budgeted-cfg','current-budgeted-loop').replace('current_budgeted_cfg','current_budgeted_loop').replace('CurrentBudgetedCfg','CurrentBudgetedLoop').replace('compiler_cfg_slice','compiler_loop_slice')
phase=replace(phase,'len(requests["module_requests"]) != 3','len(requests["module_requests"]) != 2')
phase=replace(phase,'!= [0, 1, 2]','!= [0, 1]')
phase=replace(phase,'!= [["f25"], [], []]','!= [["f112"], []]')
phase=replace(phase,'!= ["elf", "flat", "flat"]','!= ["elf", "flat"]')
phase=replace(phase,'entry = public_entry_symbol("f25", 3)','entry = public_entry_symbol("f112", 3)')
phase=replace(phase,'!= ["f25"]','!= ["f112"]')
phase=replace(phase,'requests["actual_signatures"]["f25"]["params"] != ["mutbuf", "mutbuf", "u64"]','requests["actual_signatures"]["f112"]["params"] != ["readbuf", "mutbuf", "u64"]')
phase=replace(phase,'if len(objects) != 3:','if len(objects) != 2:')
phase=replace(phase,'the actual f25/f38/f39 closure requires exactly three produced objects','the actual f112/f39 closure requires exactly two produced objects')
outer_old=(OLD/'observe_module_build.py').read_text()
assert pin(outer_old.encode())['git_blob']=='1901275e9a2bd059dfbcaf6ed43967905d185f34'
outer=assignment(assignment(outer_old,'INPUTS_PIN',expected),'PHASES',phases)
outer=replace(outer,'normal three-module CFG build','normal two-module loop build')
outer=replace(outer,'out = HERE / "attempt002"','out = HERE / "attempt001"')
outer=replace(outer,'"native_calls_requested": 7','"native_calls_requested": 5')
outer=replace(outer,'"native_calls": 7, "module_count": 3','"native_calls": 5, "module_count": 2')
outer=replace(outer,'range(3)','range(2)',2)
outer=replace(outer,'if count != 7:','if count != 5:')
outer=replace(outer,'actual_source_to_three_frontend_inputs','actual_source_to_two_frontend_inputs')
outer=replace(outer,'complete_frontend_packets_to_three_object_inputs','complete_frontend_packets_to_two_object_inputs')
outer=replace(outer,'three_actual_objects_to_normal_linker_tuple','two_actual_objects_to_normal_linker_tuple')
outer=replace(outer,'NATIVE_CFG_OWNER_EMISSION_PASS','NATIVE_LOOP_OWNER_EMISSION_PASS')
outer=replace(outer,'actual CFG owner producer call','actual loop owner producer call')
for raw in (phase,outer):ast.parse(raw)
oldf,newf=funcs(outer_old),funcs(outer)
assert set(oldf)==set(newf)
assert [n for n in oldf if oldf[n]!=newf[n]]==['verify_current_producers','main']
assert [n for n in funcs(phase_old) if funcs(phase_old)[n]!=funcs(phase)[n]]==['main']
for old,new in ((phase_old,phase),(outer_old,outer)):
 assert funcs(old)['main'].split('    finally:\n')[-1]==funcs(new)['main'].split('    finally:\n')[-1]
for name,raw in (('component_phase.py',phase),('observe_module_build.py',outer)):
 with (HERE/name).open('x') as f:f.write(raw)
diff=''.join(difflib.unified_diff(phase_old.splitlines(True),phase.splitlines(True),fromfile='retained/component_phase.py',tofile='loop/component_phase.py'))
diff+=''.join(difflib.unified_diff(outer_old.splitlines(True),outer.splitlines(True),fromfile='retained/observe_module_build.py',tofile='loop/observe_module_build.py'))
(HERE/'SOURCE.diff').write_text(diff)
names=('INPUTS.json','prepare_observer_inputs.py','observation_io.py','component_phase.py','observe_module_build.py','HOST_INTERPRETER.json')
manifest={'schema':'hepta.current-budgeted-observer-files.v1','files':{n:pin((HERE/n).read_bytes()) for n in names}}
(HERE/'OBSERVER_FILES.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
report={'status':'SOURCE_BOUND_NOT_EXECUTED','inputs':expected,'outer':pin(outer.encode()),'phase':pin(phase.encode()),'diff':pin(diff.encode()),'manifest':pin((HERE/'OBSERVER_FILES.json').read_bytes()),'original_outer_functions_unchanged':[n for n in oldf if oldf[n]==newf[n]],'phase_helpers_unchanged':['no_ambient_selection','wire','object_tables'],'main_finally_exact_in_both':True,'phases':phases,'native_calls':5,'native_seconds':30,'prepare_inspect_seconds':60,'cleanup_seconds':[3,3],'target_executed':False,'product_source_modified':False,'original_cfg_build_qualification_inherited':False,'components_run':0}
(HERE/'STATIC.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
