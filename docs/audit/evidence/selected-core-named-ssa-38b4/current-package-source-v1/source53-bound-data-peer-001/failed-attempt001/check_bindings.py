#!/usr/bin/env python3
"""Static binding and original-result review. No project import or execution."""
import ast, copy, hashlib, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
M=json.loads((ROOT/"MATERIALS.json").read_bytes())
def pin(raw,kind=b"blob"):
    if isinstance(raw,str):raw=raw.encode()
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(kind+b" "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def assign(text):
    out={}
    for n in ast.parse(text).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            out[n.targets[0].id]=(n,ast.get_source_segment(text,n))
    return out
def functions(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
pins={name:pin(raw) for name,raw in M.items()}
assert pins["reader_bound.py"]["git_blob"]=="a021350a22d8f7f73779fc13b79106f7a4e70b1f"
assert pins["reader_unbound.py"]["git_blob"]=="ee723b80bf097a067942f1c242a394e113a8cbf9"
rb,ru=assign(M["reader_bound.py"]),assign(M["reader_unbound.py"])
input_pin=ast.literal_eval(rb["INPUTS_PIN"][0].value)
assert input_pin==pins["INPUTS_bound.json"]
assert M["reader_bound.py"].replace(rb["INPUTS_PIN"][1],ru["INPUTS_PIN"][1],1)==M["reader_unbound.py"]
assert functions(M["reader_bound.py"])==functions(M["reader_unbound.py"])
assert len(functions(M["reader_bound.py"]))==20
inp=json.loads(M["INPUTS_bound.json"])
restored=copy.deepcopy(inp)
restored["original"]["conclusion"]=None
restored["artifact"]=None
restored["stderr"]=None
restored["original_terminal"]=None
assert restored==json.loads(M["INPUTS_unbound.json"])
readback=json.loads(M["READBACK.json"])
result=json.loads(M["RESULT.json"])
manifest=json.loads(M["MANIFEST.json"])
assert readback["binding"]==inp
assert readback["data_integrity_passed"] and not readback["errors"] and not readback["publication_errors"]
assert readback["status"]=="DATA_READBACK_PASS_WITH_ORIGINAL_SOURCE_GATE_PASS"
assert readback["original_source_gate_accepted"] and all(readback["original_gate_checks"].values())
assert readback["transport"]["original/RESULT.json"]==dict(pins["RESULT.json"],complete_git_readback=True)
assert readback["transport"]["original/stderr.bin"]==dict(pins["stderr.bin"],complete_git_readback=True)
assert inp["stderr"]=={k:pins["stderr.bin"][k] for k in ("bytes","sha256")}
assert result["passed"] and result["source_unchanged"] and result["runner_unchanged"]
assert result["source_before"]==result["source_after"]
assert result["runner_before"]==result["runner_after"]==json.loads(M["RUNNER.json"])
assert result["test_seconds"]==180 and result["cleanup_seconds"]==result["cleanup_escalation_seconds"]==3
t=result["test"]
assert t["tests"]==53 and t["skipped"]==0 and t["returncode"]==0
assert not t["timeout"] and t["group_terminal"] and t["echild"] and t["waitpid"] is None
assert inp["original_terminal"]=={k:result[k] if k=="passed" else t[k] for k in inp["original_terminal"]}
methods=re.findall(r"^(test_\S+) \(([^\r\n]+)\) \.\.\. ok$",M["stderr.bin"],re.M)
assert len(methods)==len(set(methods))==53
assert "\nRan 53 tests in " in M["stderr.bin"] and M["stderr.bin"].endswith("\nOK\n")
assert " ... skipped" not in M["stderr.bin"] and " ... ERROR" not in M["stderr.bin"] and " ... FAIL" not in M["stderr.bin"]
commit=M["SOURCE.commit"].encode()
assert pin(commit,b"commit")["git_blob"]==inp["source"]["head"]
assert commit.startswith(("tree "+inp["source"]["tree"]+"\nparent c5ba1b963bc6c0b993c4b0ed79591526fa154d94\n").encode())
assert not commit.endswith(b"\n")
for kind in ("native_construct_qualified","native_executed","whole_cold_qualified","whole_native_delivery_qualified"):
    assert result[kind] is False

nb,nu=assign(M["normal_bound.py"]),assign(M["normal_unbound.py"])
names=("HEAD","SOURCE_COUNT","SOURCE_BYTES","TREE","SOURCE_CONTROL_HEAD","SOURCE_CONTROL_TREE","SOURCE_CONTROL_RUN","SOURCE_CONTROL_JOB","BOUND_INPUTS")
inverse=M["normal_bound.py"]
for name in names:
    assert inverse.count(nb[name][1])==1
    inverse=inverse.replace(nb[name][1],nu[name][1],1)
assert inverse==M["normal_unbound.py"]
assert functions(M["normal_bound.py"])==functions(M["normal_unbound.py"])
assert len(functions(M["normal_bound.py"]))==20
values={n:ast.literal_eval(nb[n][0].value) for n in names}
assert values["HEAD"]==inp["source"]["head"] and values["TREE"]==inp["source"]["tree"]
assert values["SOURCE_COUNT"]==inp["source"]["files"] and values["SOURCE_BYTES"]==inp["source"]["bytes"]
for n,k in (("SOURCE_CONTROL_HEAD","runner_head"),("SOURCE_CONTROL_TREE","runner_tree"),("SOURCE_CONTROL_RUN","run_id"),("SOURCE_CONTROL_JOB","job_id")):
    assert values[n]==inp["original"][k]
old_inputs=ast.literal_eval(nu["BOUND_INPUTS"][0].value)
assert values["BOUND_INPUTS"]["root_transport"]==old_inputs["root_transport"]
control=values["BOUND_INPUTS"]["source_control"]
assert {k:control[k] for k in ("bytes","sha256","git_blob")}==manifest["archive"]
assert control["commit"]=="39cdeec4ad054c68cb2c9acb26115acd68967daf"
assert control["path"]=="docs/audit/evidence/native-archive-lz-branches-38b4/source53-original-data-v1/run49639125000/ORIGINAL_ARTIFACT.zip"
assert M["normal_bound.yml"].replace(inp["source"]["head"],"UNBOUND_FINAL_SOURCE53_COMMIT",1)==M["normal_unbound.yml"]
out={"schema":"hepta.source53-data-and-normal-binding-static-peer.v1","status":"SOURCE_BINDING_REVIEW_GO",
     "pins":pins,"reader_single_pin_complete_inverse":True,"reader_functions_whole_byte_same":20,
     "input_only_four_original_outcome_slots_changed":True,"normal_complete_nine_slot_inverse":True,
     "normal_functions_whole_byte_same":20,"normal_root_transport_unchanged":True,
     "raw_original_commit_recomputed":inp["source"]["head"],"actual_original_unique_ok_methods":len(methods),
     "original_result_budget":[180,3,3],"original_seconds":t["seconds"],
     "source53_original_small_records_read":True,"source53_zip_or_gzip_reread_by_this_peer":False,
     "map_full_readback_dependency":"Native reader d6e7145fc2aed4e137b26d757899bc58d4cbec06; this peer does not claim a second physical source read",
     "normal61_or11_executed_by_this_peer":False,"source53_reexecuted":False,
     "native_vm_worker_installed_fixture_executed":False,
     "normal_or_native_qualification_granted_by_static_review":False}
raw=(json.dumps(out,indent=2,sort_keys=True)+"\n").encode()
with (ROOT/"REVIEW.json").open("xb") as f:f.write(raw)
print(json.dumps({"review":pin(raw),"status":out["status"],"original_unique_ok":len(methods),"normal_bindings":len(names)}))
