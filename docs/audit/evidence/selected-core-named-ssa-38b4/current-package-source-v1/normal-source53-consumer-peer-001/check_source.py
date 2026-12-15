import ast, hashlib, json, re
from pathlib import Path

ROOT=Path(__file__).parent
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
files={}
for name in ("normal52","normal53","normal52-workflow","normal53-workflow",
             "normal53-diff","normal53-workflow-diff","normal53-static"):
    raw=(ROOT/(name+".txt")).read_bytes()
    files[name]=pin(raw)
old=(ROOT/"normal52.txt").read_text()
new=(ROOT/"normal53.txt").read_text()
replacements=[
 ("source52","source53",22),
 ("result['expected_tests'] == 52","result['expected_tests'] == 53",1),
 ("test['tests'] == 52","test['tests'] == 53",1),
 ("== [b'52']","== [b'53']",1),
 ("record 52 passing tests","record 53 passing tests",1),
 ("'tests': 52","'tests': 53",1),
 ("audit/hia-final-common-fresh-preseed-normal-actions-38b4-v1",
  "audit/hia-final-common-source53-fresh-preseed-normal-actions-38b4-v1",1),
]
forward=old
for before,after,count in replacements:
    assert forward.count(before)==count, (before,forward.count(before))
    forward=forward.replace(before,after)
assert forward==new
inverse=new
for before,after,count in reversed(replacements):
    assert inverse.count(after)==count, (after,inverse.count(after))
    inverse=inverse.replace(after,before)
assert inverse==old
oldast,newast=ast.parse(old),ast.parse(new)
def functions(source,tree):
    return {node.name:ast.get_source_segment(source,node) for node in tree.body
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
a,b=functions(old,oldast),functions(new,newast)
assert a.keys()==b.keys() and len(a)==20
unchanged=sorted(name for name in a if a[name]==b[name])
changed=sorted(name for name in a if a[name]!=b[name])
assert len(unchanged)==19 and changed==["read_source_control"]
def declarations(tree):
    return {node.targets[0].id:node.value for node in tree.body
            if isinstance(node,ast.Assign) and len(node.targets)==1
            and isinstance(node.targets[0],ast.Name)}
ad,bd=declarations(oldast),declarations(newast)
same_names=("SOURCE_CONTROL_FILES","SOURCE_TEST_SELECTORS","EXPECTED_SEED_SOURCES",
 "EXPECTED_SEED_CALLS","EXPECTED_PRODUCTS","EXPECTED_CALL_LABELS","ROOT_RECEIPT_PIN",
 "ROOT_ROWS","PREPARATION_OWNER_PIN","RUNNER_FILES","PROFILE","SOURCE_PHASE_PROFILE","FACTORY_PROFILE")
for name in same_names:
    assert ast.dump(ad[name])==ast.dump(bd[name]),name
none_names=("HEAD","TREE","SOURCE_COUNT","SOURCE_BYTES","SOURCE_CONTROL_HEAD",
 "SOURCE_CONTROL_TREE","SOURCE_CONTROL_RUN","SOURCE_CONTROL_JOB")
for name in none_names:
    assert ast.literal_eval(bd[name]) is None,name
assert ast.literal_eval(bd["BOUND_INPUTS"])["source_control"] is None
assert len(ast.literal_eval(bd["SOURCE_CONTROL_FILES"]))==12
assert len(ast.literal_eval(bd["SOURCE_TEST_SELECTORS"]))==9
assert len(ast.literal_eval(bd["EXPECTED_SEED_CALLS"]))==61
assert len(ast.literal_eval(bd["EXPECTED_CALL_LABELS"]))==11
assert len(ast.literal_eval(bd["EXPECTED_SEED_SOURCES"]))==16
assert len(ast.literal_eval(bd["EXPECTED_PRODUCTS"]))==6
marker="    begin, timed = time.monotonic(), False\n"
owners=[]
for source in (old,new):
    ats=[m.start() for m in re.finditer(re.escape(marker),source)]
    assert len(ats)==2
    blocks=[source[at:at+1347].encode() for at in ats]
    assert blocks[0]==blocks[1]
    assert pin(blocks[0])["sha256"]=="70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259"
    owners.append(blocks[0])
assert owners[0]==owners[1]
tailmarker="except BaseException:\n    report['status'] = 'FAIL'\n"
tails=[source[source.index(tailmarker):].encode() for source in (old,new)]
assert tails[0]==tails[1] and len(tails[0])==5398
assert pin(tails[0])["sha256"]=="a1c77062cc597a1d38a166474e58263ebf8c55bb2cbf838b569c1cb6848416c9"
ow=(ROOT/"normal52-workflow.txt").read_text()
nw=(ROOT/"normal53-workflow.txt").read_text()
wb="hia-final-common-fresh-preseed-normal-actions-38b4-v1"
wa="hia-final-common-source53-fresh-preseed-normal-actions-38b4-v1"
assert ow.count(wb)==nw.count(wa)==2
assert ow.replace(wb,wa)==nw and nw.replace(wa,wb)==ow
review={
 "schema":"hepta.audit.normal-source53-consumer-independent-static.v1",
 "status":"SOURCE_REVIEW_GO_UNBOUND_ONLY",
 "reviewer":"/root/verification_platform_recovery",
 "files":files,"whole_forward_and_inverse_equal":True,
 "functions_total":20,"unchanged_complete_functions":unchanged,
 "changed_complete_functions":changed,"unchanged_declarations":list(same_names),
 "unbound_slots":[*none_names,"BOUND_INPUTS.source_control"],
 "both_original_owner_blocks":pin(owners[0]),"complete_exception_finally_tail":pin(tails[0]),
 "workflow_inverse_equal":True,
 "source_gate_admission":{
  "tests":53,"selectors":9,"original_member_inventory":12,"source_only_required":True,
  "passed_required":True,"returncode_zero_required":True,"no_timeout_required":True,
  "group_terminal_echild_required":True,"zero_skips_required":True,
  "complete_stdout_stderr_required":True,"literal_53_OK_stderr_required":True,
  "original_before_after_full_maps_required":True,"maps_compared_to_actual_full_content_mode":True,
  "physical_fields_compared_only_within_original_gate":True,
  "actual_raw_commit_bytes_required":True,"fixed_runner_and_attempt_one_required":True,
  "old_failed_source52_accepted":False},
 "retained_native_stages":{"preseed_calls":61,"prepare_calls":11,"seed_sources":16,
  "products":6,"outer_each_seconds":600,"cleanup_seconds":[3,3],
  "preseed_invocation_seconds":30,"module_seconds":120,"producer_seconds":30,
  "changed_by_this_patch":False},
 "scope":["Only source labels, five 53-count substitutions and dedicated branch changed.",
          "The known original source52 failure remains failure and fails these admission predicates.",
          "Nine final source/control bindings are still None; no executable gate is qualified.",
          "No original source gate, package author, native, VM, Worker or installed fixture executed.",
          "No ref or workflow was activated by this review.",
          "This review does not grant whole-native, cold, ordinary or installed qualification."]
}
raw=(json.dumps(review,sort_keys=True,indent=2)+"\n").encode()
(ROOT/"INDEPENDENT_REVIEW.json").write_bytes(raw)
print(json.dumps({"report":str(ROOT/"INDEPENDENT_REVIEW.json"),**pin(raw),
 "unchanged_functions":len(unchanged),"changed_functions":changed,"status":review["status"]},sort_keys=True))

