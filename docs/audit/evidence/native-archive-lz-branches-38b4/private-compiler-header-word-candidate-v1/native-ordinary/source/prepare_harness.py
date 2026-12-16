"""Freeze four ordinary compiler calls; pure data preparation only."""
from pathlib import Path
import ast,difflib,hashlib,json,os
P=Path(__file__).resolve().parent
B=P.parent.parent
RETAINED=B/"normal-build"
PRIVATE=P.parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def put(name,b):
 p=P/name;p.parent.mkdir(parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(b)
 assert p.read_bytes()==b
 return pin(b)
def function(text,name):
 tree=ast.parse(text);n=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name)
 return "".join(text.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
old=(RETAINED/"phase.py").read_text()
assert pin(old.encode())["git_blob"]=="2b7cb3513fa9a55b2943aa4315fccc21086fab3f"
ordinary=(P/"retained/hia_selfhost_native_observer.py").read_text()
assert pin(ordinary.encode())["git_blob"]=="f5f6e7c1fcb1883d1f94e862bb79812e045b6804"
names=("group_present","send_group","native_call","finish_call")
original_functions={n:function(old,n) for n in names}
new_functions=dict(original_functions)
call=original_functions["native_call"]
assert call.count('"timeout_seconds": 30,')==1 and call.count("proc.wait(timeout=30)")==1
new_functions["native_call"]=call.replace('"timeout_seconds": 30,','"timeout_seconds": 20,').replace("proc.wait(timeout=30)","proc.wait(timeout=20)")
assert new_functions["native_call"].replace('"timeout_seconds": 20,','"timeout_seconds": 30,').replace("proc.wait(timeout=20)","proc.wait(timeout=30)")==call
tail=old[old.index('    except BaseException as exc:\n        error=exc;result["error"]'):old.index('    print(json.dumps({"status":result["status"]')]
main=(P/"MAIN.py.txt").read_text()
prefix='"""Four ordinary full-snapshot compiler calls; no installed entry or fault case."""\nfrom pathlib import Path\nimport hashlib,json,os,platform,signal,struct,subprocess,sys,time\nfrom observation_io import capture,error_record,pin,require_pin,save_json,save_raw,snapshot_paths\nHERE=Path(__file__).resolve().parent\n\n'
phase=prefix+"\n\n".join(new_functions[n] for n in names)+"\n\n"+main+tail+'''    print(json.dumps({"status":result["status"],"calls":len(result["calls"]),"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS":raise RuntimeError("ordinary compiler source comparison failed")
if __name__=="__main__":main()
'''
ast.parse(phase);put("phase.py",phase.encode())
frame_names=("_validate_frame_parameters","frame")
frame_source='"""Exact original ordinary native frame functions; no execution wrapper."""\nimport struct\nLIMIT = 1 << 20\n\n'+"\n\n".join(function(ordinary,n) for n in frame_names)+"\n"
ast.parse(frame_source);put("ordinary_frame.py",frame_source.encode())
for name,expected in (("process_owner.py","6f600ab75894859b9840c0311cc8891a67b6c53a"),("observation_io.py","e05f32426fd720e2141bb1f918d1bfe2aa29ed3e"),("phase_entry.py","9fa4feaab1eed08582560cdb126024f702bafed7")):
 raw=(RETAINED/name).read_bytes();assert pin(raw)["git_blob"]==expected;put(name,raw)
put("retained/normal_phase.py.txt",old.encode())
old_observe=(RETAINED/"observe.py").read_text()
put("retained/normal_observe.py.txt",old_observe.encode())
inputs={
 "compiler":P/"original/inputs/compiler.flat","observer":P/"original/inputs/observer.elf",
 "original_provenance":P/"original/PREPARED_INPUTS.json","original_input_manifest":P/"original/INPUTS.json",
 "input_restoration":P/"RESTORED_COMPILER_INPUTS.json","retained_source_zip":P/"SOURCE_INPUTS.zip",
 "retained_native_observer_source":P/"retained/hia_selfhost_native_observer.py",
 "retained_component_phase":P/"retained/normal_phase.py.txt",
 "render_result":PRIVATE/"render-observation-001/RESULT.json","render_readback":PRIVATE/"NORMAL_RENDER_READBACK.json",
 "source_review":PRIVATE/"SOURCE_REVIEW.json",
 "original_author":B/"render-source/tools/generate_hia_selfhost.py",
 "candidate_author":PRIVATE/"candidate-v2/tools/generate_hia_selfhost.py",
 "candidate_helper":PRIVATE/"candidate-v2/tools/hia_selfhost_private_header_words.py",
 "original_program":PRIVATE/"ORIGINAL_SOURCE.py.txt","candidate_program":PRIVATE/"CANDIDATE_SOURCE.py.txt",
}
for name in ("original","candidate"):
 for suffix,key in (("hepta","hia"),("canonical.core.json","core"),("names.json","names")):
  inputs[name+"_"+key]=PRIVATE/"render-observation-001"/(name+"."+suffix)
for i in (28,78,299):inputs["node"+str(i)+"_request"]=P/"original/inputs"/("node"+str(i)+"-request.bin")
config={"schema":"hepta.private-header-word.ordinary-compiler-inputs.v1",
 "source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","source_candidate_commit":"fa173ac131c6a16f4abc2daa7f19e659d81882c6",
 "normal_render_evidence_commit":"1b3df2258bb3188201450785daf50f63f1b67510",
 "native_calls":4,"per_call_seconds":20,"qualification_seconds":180,"cleanup_seconds":3,
 "output_capacity":1048576,"workspace_bytes":1048576,"workspace_fill":0,
 "default_enabled":False,"installed_entry_execution":False,"fault_targets_executed":False,
 "module_contract_127_reused":False,"whole_cold_qualified":False,
 "inputs":{k:{"path":str(p),**pin(p.read_bytes())} for k,p in sorted(inputs.items())},
 "sources":{name:pin((P/name).read_bytes()) for name in ("phase.py","phase_entry.py","ordinary_frame.py","process_owner.py","observation_io.py")},
 "call_plan":[
  {"label":"01-reference-original","compiler":"original B3","source":"original HIA","expected_product":"complete original B3"},
  {"label":"02-reference-candidate","compiler":"original B3","source":"candidate HIA","product":"candidate compiler data"},
  {"label":"03-candidate-original","compiler":"complete call02 output[:return]","source":"original HIA","full_response_reference":"call01 except elapsed [16,24)"},
  {"label":"04-candidate-candidate","compiler":"same complete call02 output[:return]","source":"candidate HIA","full_response_reference":"call02 except elapsed [16,24)"}
 ]}
craw=(json.dumps(config,indent=2,sort_keys=True)+"\n").encode();cp=put("INPUTS.json",craw)
observer=old_observe
old_line=next(line for line in observer.splitlines() if line.startswith("INPUT_PIN="))
observer=observer.replace(old_line,"INPUT_PIN="+repr(cp),1)
observer=observer.replace("hepta.private-frame-workspace.normal-build-observation.v1","hepta.private-header-word.ordinary-compiler-observation.v1")
observer=observer.replace('"native_driver_execution":False','"installed_entry_execution":False')
observer=observer.replace('"phase.py","phase_entry.py","process_owner.py","observation_io.py"','"phase.py","phase_entry.py","ordinary_frame.py","process_owner.py","observation_io.py"')
observer=observer.replace('HERE/"phase_entry.py",HERE/"process_owner.py"','HERE/"phase_entry.py",HERE/"ordinary_frame.py",HERE/"process_owner.py"')
observer=observer.replace('NORMAL_DRIVER_COMPONENT_BUILD_PASS','ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS')
observer=observer.replace('len(phase["calls"])!=8','len(phase["calls"])!=4')
ast.parse(observer);put("observe.py",observer.encode())
put("PHASE.diff","".join(difflib.unified_diff(old.splitlines(True),phase.splitlines(True),fromfile="retained-normal8-phase.py",tofile="ordinary-compiler4-phase.py")).encode())
put("OBSERVER.diff","".join(difflib.unified_diff(old_observe.splitlines(True),observer.splitlines(True),fromfile="retained-normal8-observe.py",tofile="ordinary-compiler4-observe.py")).encode())
rows={}
for name in names:
 actual=function(phase,name)
 assert actual==new_functions[name]
 rows[name]={"old":pin(original_functions[name].encode()),"new":pin(actual.encode()),
  "full_bytes_unchanged":name!="native_call","only_30_to_original_compiler_20_seconds":name=="native_call"}
for name in frame_names:assert function(frame_source,name)==function(ordinary,name)
assert tail in phase
report={"status":"UNEXECUTED_ORDINARY_COMPILER_HARNESS_FROZEN","native_calls_executed":0,
 "all_input_count":len(inputs),"all_input_bytes":sum(x["bytes"] for x in config["inputs"].values()),
 "functions":rows,"complete_exception_finally_tail":pin(tail.encode()),
 "frame_functions":{name:pin(function(ordinary,name).encode()) for name in frame_names},
 "owner_full_bytes_unchanged":True,"io_full_bytes_unchanged":True,"entry_full_bytes_unchanged":True,
 "per_call_seconds":20,"owner_seconds":180,"cleanup_seconds":3,
 "phase":pin(phase.encode()),"observer":pin(observer.encode()),"inputs":cp,
 "attempt_exists":(P/"attempt001").exists(),"sources":config["sources"],
 "preserves_complete_hiaobr02":True,"dynamic_field_only":[16,24],
 "candidate_flat_mode0600":True,"native_target_source_is_two_complete_current_compiler_programs":True}
assert not report["attempt_exists"]
put("STATIC.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
print(json.dumps(report,sort_keys=True))
