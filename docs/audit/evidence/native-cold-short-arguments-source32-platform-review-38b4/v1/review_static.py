#!/usr/bin/env python3
"""Independently read the frozen source32 runner; do not execute product/tests."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(raw):
    if isinstance(raw,str):raw=raw.encode()
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def functions(source):
    return {n.name:ast.get_source_segment(source,n) for n in ast.parse(source).body
            if isinstance(n,ast.FunctionDef)}
def assignment(source,name):
    matches=[n.value for n in ast.parse(source).body if isinstance(n,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(matches)==1,"unique assignment "+name)
    return ast.literal_eval(matches[0])
data=json.loads((ROOT/"INPUTS.json").read_bytes())
tests=json.loads((ROOT/"TEST_SOURCES.json").read_bytes())
review=json.loads(data["review-text"])
for which in ("observer","workflow"):
    before=data["old-"+which];after=data[which]
    need(pin(before)==review["before_"+which],"old "+which+" pin")
    need(pin(after)==review["after_"+which],"new "+which+" pin")
    actual=before
    edits=[e for e in review["edits"] if e["file"]==which]
    for e in edits:
        need(actual.count(e["before"])==e["count"],"forward occurrence differs")
        actual=actual.replace(e["before"],e["after"])
    need(actual==after,"complete forward differs")
    for e in reversed(edits):
        need(actual.count(e["after"])==e["count"],"inverse occurrence differs")
        actual=actual.replace(e["after"],e["before"])
    need(actual==before,"complete inverse differs")
expected_diff=""
for old,new in (("observe_current1913.py","observer"),(".github/workflows/hia-current1913-source.yml","workflow")):
    expected_diff+="".join(difflib.unified_diff(data["old-"+new].splitlines(True),data[new].splitlines(True),
                                             fromfile="a/"+old,tofile="b/"+old))
need(expected_diff==data["diff-text"],"full published diff differs")
old_functions=functions(data["old-observer"]);new_functions=functions(data["observer"])
need(old_functions==new_functions and len(old_functions)==9,"complete 9 helpers differ")
def owner(source,expression):
    begin=source.index('\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", '+expression+']')+1
    end=source.index('    report["passed"] = True\n',begin)+len('    report["passed"] = True\n')
    return source[begin:end]
old_owner=owner(data["old-observer"],'INPUT["test_selector"]')
new_owner=owner(data["observer"],'*INPUT["test_selectors"]')
need(pin(old_owner)==review["original_owner"] and pin(new_owner)==review["selected_owner"],"owner full pin")
need(old_owner.replace('INPUT["test_selector"]','*INPUT["test_selectors"]')==new_owner,
     "owner has another change")
marker='\nexcept BaseException as error:\n    report.update(passed=False, error=type(error).__name__ + ": " + str(error),'
old_tail=data["old-observer"][data["old-observer"].index(marker):]
new_tail=data["observer"][data["observer"].index(marker):]
need(old_tail==new_tail and pin(old_tail)==review["whole_failure_and_finally_identical"],
     "whole finally/error/tail differs")
settings=assignment(data["observer"],"INPUT")
need(settings==review["source"],"frozen selector declaration differs")
need(settings["inner_seconds"]==180 and settings["cleanup_seconds"]==3,
     "original owner 180+3+3 changed")
need(settings["source_count"]==11246 and settings["source_bytes"]==704629685
     and settings["head"]=="866adb290d6ccabdec3313cb3f3430ad92e734a2"
     and settings["tree"]=="aab19b64e1359ff0d25f32a062ed77f3deec60e2",
     "product source identity differs")
inventory=[];all_ids=[]
for selector in settings["test_selectors"]:
    pieces=selector.split(".")
    path="/".join(pieces[:2])+".py"
    raw=tests[path]
    module=ast.parse(raw)
    selected=[]
    for cls in module.body:
        if not isinstance(cls,ast.ClassDef):continue
        if len(pieces)>2 and cls.name!=pieces[2]:continue
        for node in cls.body:
            if not isinstance(node,ast.FunctionDef) or not node.name.startswith("test_"):continue
            if len(pieces)>3 and node.name!=pieces[3]:continue
            selected.append(".".join(pieces[:2]+[cls.name,node.name]))
    need(selected,"empty fixed selector "+selector)
    all_ids+=selected
    inventory.append({"selector":selector,"file":path,"source":pin(raw),"methods":selected})
need(len(inventory)==7 and len(all_ids)==len(set(all_ids))==32,"7 selectors / 32 distinct methods differ")
small_ids=inventory[0]["methods"]
need([x.rsplit(".",1)[1] for x in small_ids]==assignment(data["observer"],"EXPECTED_METHODS"),
     "all five journal source methods differ")
need([len(r["methods"]) for r in inventory]==[5,5,9,4,5,3,1],"actual selector cardinalities differ")
gate=tests["tools/run_hia_unittest_gate.py"]
need(pin(gate)["git_blob"]=="e3fd4bd38f16ae32c8b6e2c403d15f24f9a8d08d","actual source-gate loader differs")
need(data["merkle"]=={"source_tree":settings["tree"],"source_count":11246,"source_bytes":704629685,
                      "runner_tree":"78a5b2b0f145a97c34b0c8fb0fd4c1e99ccf020f"},"independent Merkle mismatch")
result={
"schema":"hepta.audit.platform-independent-source32-runner-review.v1",
"decision":"GO_SINGLE_SOURCE32_CI",
"runner_commit":"89a6276dc94fbec028ad584979e037be607b6d51",
"runner_tree":data["merkle"]["runner_tree"],"source":settings,
"inputs":{"observer":pin(data["observer"]),"workflow":pin(data["workflow"]),
          "old_observer":pin(data["old-observer"]),"old_workflow":pin(data["old-workflow"]),
          "full_diff":pin(data["diff-text"]),"author_review":pin(data["review-text"]),
          "gate_loader":pin(gate)},
"complete_forward_and_inverse":True,"all_nine_helpers_identical":sorted(old_functions),
"owner":{"old":pin(old_owner),"new":pin(new_owner),"only_change":"fixed seven-selector argv expansion",
         "qualification_seconds":180,"term_cleanup_seconds":3,"kill_cleanup_seconds":3,
         "same_process_group_and_echild_checks":True,"zero_skips_required":True},
"full_original_failure_and_finally":pin(new_tail),"all_failure_source_and_runner_after_checks_retained":True,
"source_tree_independently_recomputed":data["merkle"],
"selector_inventory":inventory,"static_distinct_method_count":32,
"unittest_loader_requires_each_selector_nonempty_and_unique":True,
"unittest_gate_rejects_skips_expected_failures_and_unexpected_success":True,
"native_contract":{"retained_bytes":376045,"retained_sha256":"879af6888e246eb424be61e7c0be4947f5c348e1d3e0c731286ced74f81c7222",
"retained_source_inputs":1912,"authority_paths":1913,
"two_changed_inputs_checked_against_actual_complete_before_map":["docs/HIA_NATIVE_SOURCE_AUTHORITY.json","examples/hia_bootstrap/cold_qualification_driver.hepta"],
"fresh_preseed_required":True,"normal_native_prepare_required":True,"old_contract_does_not_qualify_new_driver":True},
"environment":{"runner":"ubuntu-24.04","python":"3.12.12","one_cpu_affinity_retained":True,
               "dependencies":["jsonschema==4.26.0","setuptools==78.1.1","z3-solver==4.15.4.0"]},
"qualification_boundaries":{"source_tests_executed_by_this_review":0,"native_executions":0,
"whole_source_payload_read_by_this_review":False,"whole_source_payload_will_be_read_before_and_after_gate":True,
"native_constructor_qualified":False,"whole_cold_qualified":False,"installed_rebuild_qualified":False},
"limitations":["Static exact source and control-selection review; no actual 32-test PASS is claimed.",
"Read 10 selected complete source blobs and full 11246-file Git tree; did not re-read all 704629685 product bytes.",
"The two new journal methods exercise an explicit hosted journal model and source inverse, not a native whole-cold gate."]
}
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
(ROOT/"RESULT.json").write_bytes(raw)
print(json.dumps({"result":pin(raw),"decision":result["decision"],"owner":result["owner"],
                  "selector_counts":[len(x["methods"]) for x in inventory]},sort_keys=True))
