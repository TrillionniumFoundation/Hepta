from pathlib import Path
import ast
import difflib
import hashlib
import json

HERE=Path(__file__).resolve().parent
old=(HERE/"original/observe_current1913.py").read_text()
old_workflow=(HERE/"original/hia-current1913-source.yml").read_text()
edits=[]
def change(before,after,count=1):
    global text
    assert text.count(before)==count,(before,text.count(before))
    text=text.replace(before,after)
    edits.append(dict(before=before,after=after,count=count))
text=old
tree=ast.parse(old)
def literal_assignment(name):
    return next(n for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1
                and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name)
input_node=literal_assignment("INPUT")
for key,value in zip(input_node.value.keys,input_node.value.values):
    name=ast.literal_eval(key)
    if name in ("head","tree","source_count","source_bytes","expected_tests","native_authority_sha256"):
        if name == "expected_tests":
            change('    "source_bytes": None,\n    "expected_tests": 53,\n',
                   '    "source_bytes": None,\n    "expected_tests": None,\n')
            continue
        line=old.splitlines(keepends=True)[value.lineno-1]
        before=ast.get_source_segment(old,value)
        old_line=line
        new_line=line[:value.col_offset]+"None"+line[value.end_col_offset:]
        change(old_line,new_line)
change('        "tests.test_hia_release_build_entry_parent"\n',
       '        "tests.test_hia_release_build_entry_parent",\n'
       '        "tests.test_hia_current_base_ndu_profile",\n'
       '        "tests.test_hia_reference_word_current_cold_profile"\n')
change('}\n# Complete actual contract bytes',
       '}\nNATIVE_AUTHORITY_COUNT = None\nNATIVE_INPUT_COUNT = None\n# Complete actual contract bytes')
for name in ("PENDING_NATIVE_CONTRACT_PIN","EXPECTED_CHANGED_NATIVE_INPUTS"):
    node=literal_assignment(name)
    line=old.splitlines(keepends=True)[node.lineno-1]
    change(line,name+" = None\n")
change('RUNNER_BRANCH = "audit/hia-after-prepare-source53-actions-38b4-v1"',
       'RUNNER_BRANCH = "audit/hia-current-base-final-source-controls-38b4-v1"')
change('        INPUT["source_bytes"], PENDING_NATIVE_CONTRACT_PIN, EXPECTED_CHANGED_NATIVE_INPUTS)):\n',
       '        INPUT["source_bytes"], INPUT["expected_tests"], INPUT["native_authority_sha256"],\n'
       '        NATIVE_AUTHORITY_COUNT, NATIVE_INPUT_COUNT,\n'
       '        PENDING_NATIVE_CONTRACT_PIN, EXPECTED_CHANGED_NATIVE_INPUTS)):\n')
change('final source53 input identity and exact pending contract relation are unbound',
       'final source-control identity, complete method count and exact contract relation are unbound')
change('    "expected_tests": 53,\n','    "expected_tests": INPUT["expected_tests"],\n')
change('and len(authority_value["paths"]) == 1913','and len(authority_value["paths"]) == NATIVE_AUTHORITY_COUNT')
change('{**pin(authority), "files": 1913, "changed": False}',
       '{**pin(authority), "files": NATIVE_AUTHORITY_COUNT, "changed": False}')
change('type(native_files) is dict and len(native_files) == 1912',
       'type(native_files) is dict and len(native_files) == NATIVE_INPUT_COUNT')
change('"old_contract": pin(contract_raw), "source_inputs": 1912,',
       '"old_contract": pin(contract_raw), "source_inputs": NATIVE_INPUT_COUNT,')
restored=text
for e in reversed(edits):
    assert restored.count(e["after"])==e["count"]
    restored=restored.replace(e["after"],e["before"])
assert restored==old
ast.parse(text)
def bodies(s):
    return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
assert bodies(old)==bodies(text)
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())
owner_start='    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]\n'
owner_end='    report["passed"] = True\n'
def owner(s):
    start=s.index(owner_start);end=s.index(owner_end,start)+len(owner_end)
    return s[start:end].encode()
assert owner(old)==owner(text)
assert pin(owner(text))["sha256"]=="676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e"
tail=old[old.index("\nfinally:\n"):]
assert text[text.index("\nfinally:\n"):]==tail
current_input=ast.literal_eval(next(n.value for n in ast.parse(text).body
             if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
             and n.targets[0].id=="INPUT"))
previous_input=ast.literal_eval(input_node.value)
assert current_input["test_selectors"][:9]==previous_input["test_selectors"]
assert len(current_input["test_selectors"])==11
assert current_input["expected_tests"] is None
workflow_edits=[
 ("Final common original fifty-two controls and codec-stage boundary","Final complete original and current source controls"),
 ("audit/hia-after-prepare-source53-actions-38b4-v1","audit/hia-current-base-final-source-controls-38b4-v1"),
 ("group: hia-after-prepare-source53-actions-38b4-v1","group: hia-current-base-final-source-controls-38b4-v1"),
 ("ref: 27cf72205df9af0c740f13c1f54acc078ee2b0df","ref: UNBOUND_FINAL_SOURCE_COMMIT"),
 ("Run all original fifty-two controls and the codec-stage boundary control once","Run complete original selectors and both current profile modules once"),
]
workflow=old_workflow
for before,after in workflow_edits:
    assert workflow.count(before)==1,before
    workflow=workflow.replace(before,after)
inverse=workflow
for before,after in reversed(workflow_edits):
    assert inverse.count(after)==1,after
    inverse=inverse.replace(after,before)
assert inverse==old_workflow
out=HERE/"unbound";out.mkdir(exist_ok=False)
files={"observe_current1913.py":text.encode(),"hia-current1913-source.yml":workflow.encode(),
       "SOURCE.diff":"".join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile="original",tofile="unbound")).encode(),
       "WORKFLOW.diff":"".join(difflib.unified_diff(old_workflow.splitlines(True),workflow.splitlines(True),fromfile="original",tofile="unbound")).encode(),
       "EDITS.json":(json.dumps(edits,sort_keys=True,indent=2)+"\n").encode()}
for name,raw in files.items():(out/name).write_bytes(raw)
review=dict(status="STATIC_ONLY_UNBOUND_FINAL_SOURCE_CONTROLS",
 original=pin(old.encode()),observer=pin(text.encode()),workflow=pin(workflow.encode()),
 complete_original_selectors_retained=current_input["test_selectors"][:9],
 added_complete_modules=current_input["test_selectors"][9:],
 expected_test_count=None,actual_final_source_head=None,
 whole_source_inverse_exact=True,whole_workflow_inverse_exact=True,
 complete_function_bodies_identical=list(bodies(old)),original_owner=pin(owner(text)),
 original_finally_tail=pin(tail.encode()),owner_seconds=180,term_seconds=3,kill_seconds=3,
 source_gate_qualified=False,project_imported=False,native_executed=False,
 no_new_runner_or_ref_activated=True,
 scope="Bind exact final source, native authority/contract domain and complete method inventory only after source freeze.")
raw=(json.dumps(review,sort_keys=True,indent=2)+"\n").encode()
(out/"STATIC_REVIEW.json").write_bytes(raw)
print(json.dumps(dict(observer=pin(text.encode()),workflow=pin(workflow.encode()),
review=pin(raw),selectors=11,expected_tests=None,output=str(out))))
