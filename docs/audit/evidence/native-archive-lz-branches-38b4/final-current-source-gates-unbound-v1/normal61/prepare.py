from pathlib import Path
import ast
import difflib
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
ORIGINAL=Path("/workspace/scratch/38b49c2e4241/native-continuation-001/current-fresh61-001/observe_normal61.original.py")
old=ORIGINAL.read_text()
old_workflow=(HERE/"original/hia-fresh-preseed-normal.yml").read_text()
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())
assert pin(old.encode())["git_blob"]=="f665e5917a66792980fd34953da0cb08631f77ba"
assert pin(old_workflow.encode())["git_blob"]=="6f18aa01ff05954728c118df2849bd784d23bfba"
text=old
edits=[]
def change(before,after,count=1):
    global text
    assert text.count(before)==count,(before,text.count(before))
    text=text.replace(before,after)
    edits.append(dict(before=before,after=after,count=count))
tree=ast.parse(old)
assignments={n.targets[0].id:n for n in tree.body if isinstance(n,ast.Assign)
             and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
for name in ("HEAD","TREE","SOURCE_COUNT","SOURCE_BYTES","SOURCE_CONTROL_HEAD",
             "SOURCE_CONTROL_TREE","SOURCE_CONTROL_RUN","SOURCE_CONTROL_JOB"):
    change(ast.get_source_segment(old,assignments[name]),name+" = None")
change("PROFILE = 'current-composition-ndu-v1'","PROFILE = 'current-base-ndu-v1'")
change("FACTORY_PROFILE = 'current-word-factory-v1'\n",
       "FACTORY_PROFILE = 'current-word-factory-v1'\nREFERENCE_VM_PROFILE = 'current-guarded-word-v1'\n"
       "SOURCE_CONTROL_TEST_COUNT = None\nNATIVE_AUTHORITY_PIN = None\nNATIVE_AUTHORITY_COUNT = None\n")
change("RUNNER_BRANCH = 'audit/hia-after-prepare-source53-fresh-preseed-normal-actions-38b4-v1'",
       "RUNNER_BRANCH = 'audit/hia-current-base-final-fresh-preseed-normal-38b4-v1'")
change("    'tests.test_hia_release_build_entry_parent')",
       "    'tests.test_hia_release_build_entry_parent',\n"
       "    'tests.test_hia_current_base_ndu_profile',\n"
       "    'tests.test_hia_reference_word_current_cold_profile')")
bound_dict=assignments["BOUND_INPUTS"].value
original_root=None
for k,v in zip(bound_dict.keys,bound_dict.values):
    if ast.literal_eval(k)=="source_control":change("'source_control': "+ast.get_source_segment(old,v),"'source_control': None")
    if ast.literal_eval(k)=="root_transport":original_root=ast.literal_eval(v)
change("result['expected_tests'] == 53","result['expected_tests'] == SOURCE_CONTROL_TEST_COUNT")
change("test['tests'] == 53","test['tests'] == SOURCE_CONTROL_TEST_COUNT")
change("== [b'53']","== [str(SOURCE_CONTROL_TEST_COUNT).encode('ascii')]")
change("source53 complete original output does not record 53 passing tests",
       "source gate complete original output does not record every bound passing test")
change("'tests': 53, 'reexecuted': False","'tests': SOURCE_CONTROL_TEST_COUNT, 'reexecuted': False")
change("    'qualification_factory_profile': FACTORY_PROFILE, 'source_control_tests_reexecuted': False,",
       "    'qualification_factory_profile': FACTORY_PROFILE, 'reference_vm_profile': REFERENCE_VM_PROFILE,\n"
       "    'source_control_tests_reexecuted': False,")
change("            and type(BOUND_INPUTS['source_control']) is dict,",
       "            and type(BOUND_INPUTS['source_control']) is dict\n"
       "            and all(value is not None for value in (HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES,\n"
       "                SOURCE_CONTROL_HEAD, SOURCE_CONTROL_TREE, SOURCE_CONTROL_RUN, SOURCE_CONTROL_JOB,\n"
       "                SOURCE_CONTROL_TEST_COUNT, NATIVE_AUTHORITY_PIN, NATIVE_AUTHORITY_COUNT)),")
change("pin(authority_raw) == {'bytes': 114992, 'sha256':\n"
       "        '08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c'}",
       "pin(authority_raw) == NATIVE_AUTHORITY_PIN")
change("len(authority['paths']) == 1913","len(authority['paths']) == NATIVE_AUTHORITY_COUNT")
change("'paths': 1913, **pin(authority_raw)","'paths': NATIVE_AUTHORITY_COUNT, **pin(authority_raw)")
change("        '--qualification-factory-profile', FACTORY_PROFILE]",
       "        '--qualification-factory-profile', FACTORY_PROFILE,\n"
       "        '--reference-vm-profile', REFERENCE_VM_PROFILE]")
change("    assert body['qualification_factory_profile'] == FACTORY_PROFILE\n",
       "    assert body['qualification_factory_profile'] == FACTORY_PROFILE\n"
       "    assert body['reference_vm_profile'] == REFERENCE_VM_PROFILE\n")
change("body['source_count'] == 1913","body['source_count'] == NATIVE_AUTHORITY_COUNT")
restored=text
for e in reversed(edits):
    assert restored.count(e["after"])==e["count"],e
    restored=restored.replace(e["after"],e["before"])
assert restored==old
def bodies(raw):
    return {n.name:ast.get_source_segment(raw,n) for n in ast.parse(raw).body
            if isinstance(n,ast.FunctionDef)}
old_bodies,new_bodies=bodies(old),bodies(text)
assert set(old_bodies)==set(new_bodies)
equal=[n for n in old_bodies if old_bodies[n]==new_bodies[n]]
assert len(equal)==19 and set(old_bodies)-set(equal)=={"read_source_control"}
marker="    begin, timed = time.monotonic(), False\n"
owners=[text[m.start():m.start()+1347].encode() for m in re.finditer(re.escape(marker),text)]
assert len(owners)==2 and owners[0]==owners[1]
assert pin(owners[0])["sha256"]=="70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259"
tail=old[old.index("\nfinally:\n"):]
assert text[text.index("\nfinally:\n"):]==tail
new_assignments={n.targets[0].id:n for n in ast.parse(text).body if isinstance(n,ast.Assign)
                and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
for name in ("EXPECTED_SEED_SOURCES","EXPECTED_SEED_CALLS","EXPECTED_PRODUCTS","ROOT_ROWS","ROOT_RECEIPT_PIN",
             "EXPECTED_CALL_LABELS","PREPARATION_OWNER_PIN","SOURCE_CONTROL_FILES"):
    assert ast.dump(assignments[name])==ast.dump(new_assignments[name])
assert ast.literal_eval(new_assignments["BOUND_INPUTS"].value)["root_transport"]==original_root
selectors=ast.literal_eval(new_assignments["SOURCE_TEST_SELECTORS"].value)
assert selectors[:9]==ast.literal_eval(assignments["SOURCE_TEST_SELECTORS"].value)
assert len(selectors)==11
workflow_edits=[
 ("Fresh final-source preseed and normal preparation","Fresh final common source preseed and four-profile normal preparation"),
 ("audit/hia-after-prepare-source53-fresh-preseed-normal-actions-38b4-v1","audit/hia-current-base-final-fresh-preseed-normal-38b4-v1"),
 ("group: hia-after-prepare-source53-fresh-preseed-normal-actions-38b4-v1","group: hia-current-base-final-fresh-preseed-normal-38b4-v1"),
 ("ref: 27cf72205df9af0c740f13c1f54acc078ee2b0df","ref: UNBOUND_FINAL_SOURCE_COMMIT")]
workflow=old_workflow
for before,after in workflow_edits:
    assert workflow.count(before)==1
    workflow=workflow.replace(before,after)
inverse=workflow
for before,after in reversed(workflow_edits):
    assert inverse.count(after)==1
    inverse=inverse.replace(after,before)
assert inverse==old_workflow
out=HERE/"unbound";out.mkdir(exist_ok=False)
files={"observe_native_prepare.py":text.encode(),"hia-fresh-preseed-normal.yml":workflow.encode(),
       "SOURCE.diff":"".join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile="original-f665",tofile="final-unbound")).encode(),
       "WORKFLOW.diff":"".join(difflib.unified_diff(old_workflow.splitlines(True),workflow.splitlines(True),fromfile="original",tofile="final-unbound")).encode(),
       "EDITS.json":(json.dumps(edits,sort_keys=True,indent=2)+"\n").encode()}
for name,raw in files.items():(out/name).write_bytes(raw)
(HERE/"original/observe_native_prepare.py").write_text(old)
review=dict(status="STATIC_ONLY_UNBOUND_SAME_SOURCE_61_11",
 original_observer=pin(old.encode()),observer=pin(text.encode()),workflow=pin(workflow.encode()),
 whole_source_inverse_exact=True,whole_workflow_inverse_exact=True,
 complete_unchanged_functions=equal,changed_function="read_source_control",
 original_owner=pin(owners[0]),original_owner_occurrences=2,
 complete_finally_tail=pin(tail.encode()),
 preseed_invocations=61,preseed_source_roles=16,preseed_products=6,bootstrap_roots=7,
 normal_calls=11,preseed_owner_seconds=600,normal_owner_seconds=600,
 native_per_call_seconds=30,normal_module_seconds=120,normal_producer_seconds=30,
 term_seconds=3,kill_seconds=3,complete_normal_source_gate_selectors=list(selectors),
 actual_source_gate_test_count=None,source_head=None,
 current_profiles=["current-base-ndu-v1","current-source-length-frame-v1",
 "current-word-factory-v1","current-guarded-word-v1"],
 source_changed_lists_for_strict_construct="must be empty in actual final original results",
 no_ref_or_runner_activated=True,project_imported=False,native_executed=False,
 qualification_transferred=False)
raw=(json.dumps(review,sort_keys=True,indent=2)+"\n").encode()
(out/"STATIC_REVIEW.json").write_bytes(raw)
print(json.dumps(dict(observer=pin(text.encode()),workflow=pin(workflow.encode()),
review=pin(raw),output=str(out),unchanged_functions=len(equal))))
